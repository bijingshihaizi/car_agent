"""
LLM 统一网关 — 二手车评估 Agent 的 AI 模型调用入口

职责：
1. 统一的多模型调用接口（Agnes / OpenAI / 本地）
2. Token 统计 + 成本计算
3. 调用日志持久化（JSON + SQLite 双写）
4. 自动重试 + 限流
"""

import os
import time
import json
import base64
import hashlib
import requests
import urllib3
from datetime import datetime
from typing import Optional, List, Dict, Any, Union

from app.core.config import settings, ModelConfig

# 关闭SSL警告
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
requests.packages.urllib3.disable_warnings()


# ─── 模型价格配置 ─────────────────────────────────────────────

MODEL_PRICES = {
    "agnes-2.0-flash":      {"prompt": 0.0, "completion": 0.0},
    "agnes-2.0":            {"prompt": 0.0, "completion": 0.0},
    "agnes-image-20-flash": {"prompt": 0.0, "completion": 0.0},
    "agnes-video-v20":      {"prompt": 0.0, "completion": 0.0},
    "gpt-4o":               {"prompt": 2.50, "completion": 10.00},
    "gpt-4o-mini":          {"prompt": 0.15, "completion": 0.60},
    "deepseek-chat":        {"prompt": 0.14, "completion": 0.28},
}


class ModelClient:
    """
    AI 模型统一网关（参考你项目2的设计风格）
    
    使用方式：
        client = ModelClient()
        result = client.chat("你好")
        stats = client.get_stats()
    """
    
    def __init__(self):
        self._session = requests.Session()
        self._session.verify = False
        
        # Token 统计
        self.total_input_tokens = 0
        self.total_output_tokens = 0
        self.total_cost_rmb = 0.0
        self.call_count = 0
        self.call_logs: List[Dict[str, Any]] = []
        
        # 限流
        self._request_timestamps: List[float] = []
        self.rate_limit_rpm = 30
        
        # 成本日志文件
        self._cost_log_path = "data/gateway_cost.json"
        os.makedirs("data", exist_ok=True)
        self._stats_path = "data/gateway_stats.json"
        self._load_stats()
        
        print(f"[网关] 初始化完成")
        print(f"[网关] 默认模型: {settings.get_text_model().model_name}")
        print(f"[网关] API地址: {settings.get_text_model().api_base}")


    def _load_stats(self):
        """从文件加载统计"""
        if os.path.exists(self._stats_path):
            try:
                with open(self._stats_path, "r") as f:
                    data = json.load(f)
                    self.total_input_tokens = data.get("total_input_tokens", 0)
                    self.total_output_tokens = data.get("total_output_tokens", 0)
                    self.total_cost_rmb = data.get("total_cost_rmb", 0.0)
                    self.call_count = data.get("call_count", 0)
            except:
                pass

    def _save_stats(self):
        """保存统计到文件"""
        os.makedirs("data", exist_ok=True)
        with open(self._stats_path, "w") as f:
            json.dump({
                "total_input_tokens": self.total_input_tokens,
                "total_output_tokens": self.total_output_tokens,
                "total_cost_rmb": self.total_cost_rmb,
                "call_count": self.call_count,
            }, f)
    
    # ─── 限流 ─────────────────────────────────────────────────
    
    def _check_rate_limit(self):
        """滑动窗口限流"""
        now = time.time()
        self._request_timestamps = [
            t for t in self._request_timestamps if now - t < 60
        ]
        if len(self._request_timestamps) >= self.rate_limit_rpm:
            wait_time = 60 - (now - self._request_timestamps[0])
            if wait_time > 0:
                print(f"[网关] 限流等待 {wait_time:.1f}s")
                time.sleep(wait_time)
        self._request_timestamps.append(time.time())
    
    # ─── 成本计算 ─────────────────────────────────────────────
    
    def _calculate_cost(self, prompt_tokens: int, completion_tokens: int, 
                        model: str) -> float:
        """计算调用成本（美元）"""
        prices = MODEL_PRICES.get(model, {"prompt": 0.0, "completion": 0.0})
        cost = (prompt_tokens / 1_000_000) * prices["prompt"] + \
               (completion_tokens / 1_000_000) * prices["completion"]
        return cost
    
    # ─── 日志持久化 ───────────────────────────────────────────
    
    def _save_log(self, record: dict):
        """保存调用日志到JSON文件"""
        logs = []
        if os.path.exists(self._cost_log_path):
            try:
                with open(self._cost_log_path, "r", encoding="utf-8") as f:
                    logs = json.load(f)
            except (json.JSONDecodeError, FileNotFoundError):
                logs = []
        logs.append(record)
        # 只保留最近1000条
        if len(logs) > 1000:
            logs = logs[-1000:]
        with open(self._cost_log_path, "w", encoding="utf-8") as f:
            json.dump(logs, f, ensure_ascii=False, indent=2)
    
    # ─── 核心调用方法 ─────────────────────────────────────────
    
    def _call_chat_completion(
        self,
        api_base: str,
        api_key: str,
        model_name: str,
        messages: List[Dict[str, Any]],
        max_tokens: int = 4096,
        temperature: float = 0.3,
        max_retries: int = 3,
        **kwargs
    ) -> dict:
        """
        调用 OpenAI 兼容接口（带重试、统计、日志）
        """
        url = f"{api_base.rstrip('/')}/chat/completions"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": model_name,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
            **kwargs
        }
        
        self._check_rate_limit()
        
        last_error = None
        for attempt in range(max_retries):
            try:
                start_time = time.time()
                response = self._session.post(
                    url, json=payload, headers=headers, 
                    timeout=(30, 120)
                )
                elapsed_ms = int((time.time() - start_time) * 1000)
                response.raise_for_status()
                result = response.json()
                
                # 提取 usage
                usage = result.get("usage", {})
                prompt_tokens = usage.get("prompt_tokens", 0)
                completion_tokens = usage.get("completion_tokens", 0)
                total_tokens = usage.get("total_tokens", 0)
                
                # 计算成本
                cost_usd = self._calculate_cost(prompt_tokens, completion_tokens, model_name)
                cost_rmb = round(cost_usd * 7.2, 6)
                
                # 累计统计
                self.total_input_tokens += prompt_tokens
                self.total_output_tokens += completion_tokens
                self.total_cost_rmb += cost_rmb
                self.call_count += 1
                self._save_stats()  # ← 持久化到文件

                # 记录日志
                log_entry = {
                    "timestamp": datetime.now().isoformat(),
                    "model": model_name,
                    "prompt_tokens": prompt_tokens,
                    "completion_tokens": completion_tokens,
                    "total_tokens": total_tokens,
                    "cost_usd": round(cost_usd, 6),
                    "cost_rmb": cost_rmb,
                    "duration_ms": elapsed_ms,
                    "attempt": attempt + 1,
                }
                self.call_logs.append(log_entry)
                self._save_log(log_entry)
                
                print(f"[网关] ✅ {model_name} | "
                      f"输入:{prompt_tokens} | 输出:{completion_tokens} | "
                      f"耗时:{elapsed_ms}ms | 费用:¥{cost_rmb}")
                
                return result
                
            except requests.exceptions.RequestException as e:
                last_error = e
                print(f"[网关] ⚠️ 第{attempt+1}次失败: {e}")
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)
                continue
        
        raise RuntimeError(f"[网关] 调用失败，已重试{max_retries}次: {last_error}")
    
    # ─── 文本对话 ─────────────────────────────────────────────
    
    def chat(
        self,
        messages: Union[str, List[Dict[str, str]]],
        system_prompt: Optional[str] = None,
        model_config: Optional[ModelConfig] = None,
        json_mode: bool = False,
    ) -> str:
        """文本对话"""
        if model_config is None:
            model_config = settings.get_text_model()
        
        full_messages = []
        sp = system_prompt or ""
        if json_mode:
            sp += "\n请始终以有效的JSON格式返回结果，不要包含```json```标记。"
        if sp:
            full_messages.append({"role": "system", "content": sp})
        
        if isinstance(messages, str):
            full_messages.append({"role": "user", "content": messages})
        else:
            full_messages.extend(messages)
        
        result = self._call_chat_completion(
            api_base=model_config.api_base,
            api_key=model_config.api_key,
            model_name=model_config.model_name,
            messages=full_messages,
            max_tokens=model_config.max_tokens,
            temperature=model_config.temperature,
        )
        
        return result["choices"][0]["message"]["content"]
    
    # ─── 图片分析 ─────────────────────────────────────────────
    
    def analyze_image(
        self,
        prompt: str,
        image_url: Optional[str] = None,
        image_path: Optional[str] = None,
        image_base64: Optional[str] = None,
        model_config: Optional[ModelConfig] = None,
        json_mode: bool = True,
    ) -> str:
        """图片分析（多模态）"""
        if model_config is None:
            model_config = settings.get_vision_model()
        
        if image_url:
            image_block = {"type": "image_url", "image_url": {"url": image_url}}
        elif image_base64:
            data_uri = f"data:image/jpeg;base64,{image_base64}"
            image_block = {"type": "image_url", "image_url": {"url": data_uri}}
        elif image_path:
            with open(image_path, "rb") as f:
                encoded = base64.b64encode(f.read()).decode("utf-8")
            data_uri = f"data:image/jpeg;base64,{encoded}"
            image_block = {"type": "image_url", "image_url": {"url": data_uri}}
        else:
            raise ValueError("必须提供 image_url、image_path 或 image_base64")
        
        system_text = "你是一个专业的车辆外观检测专家。"
        if json_mode:
            system_text += " 请以JSON格式返回分析结果。"
        
        messages = [
            {"role": "system", "content": system_text},
            {"role": "user", "content": [
                {"type": "text", "text": prompt},
                image_block
            ]}
        ]
        
        result = self._call_chat_completion(
            api_base=model_config.api_base,
            api_key=model_config.api_key,
            model_name=model_config.model_name,
            messages=messages,
            max_tokens=model_config.max_tokens,
            temperature=model_config.temperature,
        )
        
        return result["choices"][0]["message"]["content"]
    
    # ─── 统计接口 ─────────────────────────────────────────────
    
    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息（对标你项目2的 get_stats）"""
        avg_tokens = (
            (self.total_input_tokens + self.total_output_tokens) / self.call_count
            if self.call_count > 0 else 0
        )
        return {
            "total_calls": self.call_count,
            "total_input_tokens": self.total_input_tokens,
            "total_output_tokens": self.total_output_tokens,
            "total_tokens": self.total_input_tokens + self.total_output_tokens,
            "total_cost_rmb": round(self.total_cost_rmb, 6),
            "avg_tokens_per_call": int(avg_tokens),
            "avg_cost_per_call": round(self.total_cost_rmb / self.call_count, 6) if self.call_count > 0 else 0,
        }
    
    def reset_stats(self):
        """重置统计"""
        self.total_input_tokens = 0
        self.total_output_tokens = 0
        self.total_cost_rmb = 0.0
        self.call_count = 0
        self.call_logs = []

    # ─── 图片生成（展台效果） ─────────────────────────────────
    
    def generate_showcase_image(
        self,
        prompt: str,
        image_base64: Optional[str] = None,
        image_url: Optional[str] = None,
        size: str = "1024x768",
        model_config: Optional[ModelConfig] = None,
    ) -> str:
        """
        图生图：基于车辆原图生成展台效果图
        
        参数:
            prompt: 图片编辑提示词
            image_base64: 原图Base64
            image_url: 原图URL
            size: 输出尺寸
        
        返回:
            生成图片的URL
        """
        if model_config is None:
            model_config = settings.get_vision_model()
        
        url = f"{model_config.api_base.rstrip('/')}/images/generations"
        headers = {
            "Authorization": f"Bearer {model_config.api_key}",
            "Content-Type": "application/json"
        }
        
        # 构建输入图片
        if image_base64:
            img_input = f"data:image/jpeg;base64,{image_base64}"
        elif image_url:
            img_input = image_url
        else:
            raise ValueError("必须提供 image_base64 或 image_url")
        
        payload = {
            "model": "agnes-image-2.1-flash",
            "prompt": prompt,
            "size": size,
            "extra_body": {
                "image": [img_input],
                "response_format": "url"
            }
        }
        
        print(f"[网关] 🎨 生成展台图...")
        response = self._session.post(url, json=payload, headers=headers, timeout=(30, 180))
        response.raise_for_status()
        result = response.json()
        
        image_url_result = result["data"][0]["url"]
        print(f"[网关] ✅ 展台图生成成功: {image_url_result[:80]}...")
        
        return image_url_result

# ─── 全局单例 ─────────────────────────────────────────────────

model_client = ModelClient()
print(f"[网关] 实例ID: {id(model_client)}")