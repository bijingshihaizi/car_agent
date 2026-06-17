from pydantic_settings import BaseSettings
from typing import Optional, List
from pydantic import Field
import os


# ============================================================
# 单个模型配置
# ============================================================

class ModelConfig(BaseSettings):
    """单个模型的基础配置"""
    api_base: str = ""
    api_key: str = ""
    model_name: str = ""
    max_tokens: int = 4096
    temperature: float = 0.7
    timeout: int = 120
    max_retries: int = 3


# ============================================================
# 各供应商模型配置（预设）
# ============================================================

class AgnesFlashConfig(ModelConfig):
    """
    Agnes-2.0-Flash 配置
    特点：多模态（文本+图片）、256K上下文、免费
    """
    model_name: str = "agnes-2.0-flash"
    api_base: str = "https://apihub.agnes-ai.com/v1"
    api_key: str = ""
    
    # 评估场景建议参数
    max_tokens: int = 4096
    temperature: float = 0.3
    max_image_size_mb: float = 10.0
    supported_image_formats: List[str] = ["jpg", "jpeg", "png", "webp"]
    
    # Thinking模式（代码/推理任务时启用）
    enable_thinking: bool = False
    thinking_budget_tokens: int = 2048


class AgnesImageConfig(ModelConfig):
    """
    Agnes-Image-20-Flash 配置（专用图片模型，如果和flash不同）
    暂时用同一配置，后续根据实际文档调整
    """
    model_name: str = "agnes-image-20-flash"
    api_base: str = "https://apihub.agnes-ai.com/v1"
    api_key: str = ""
    max_tokens: int = 2048
    temperature: float = 0.2


class AgnesVideoConfig(ModelConfig):
    """
    Agnes-Video-V20 配置（视频专用模型）
    """
    model_name: str = "agnes-video-v20"
    api_base: str = "https://apihub.agnes-ai.com/v1"
    api_key: str = ""
    max_tokens: int = 4096
    temperature: float = 0.2
    supported_video_formats: List[str] = ["mp4", "mov", "avi", "webm"]
    max_video_size_mb: float = 100.0
    max_duration_seconds: int = 300


class OpenAIConfig(ModelConfig):
    """OpenAI GPT-4o 备选配置"""
    model_name: str = "gpt-4o"
    api_base: str = "https://api.openai.com/v1"
    api_key: str = ""
    max_tokens: int = 4096
    temperature: float = 0.3


class LocalOllamaConfig(ModelConfig):
    """本地Ollama模型备选配置"""
    model_name: str = "qwen2.5"
    api_base: str = "http://localhost:11434/v1"
    api_key: str = "ollama"
    max_tokens: int = 4096
    temperature: float = 0.3


# ============================================================
# RAG与向量数据库配置
# ============================================================

class RAGConfig(BaseSettings):
    """RAG检索增强生成配置"""
    embedding_model: str = "text-embedding-3-small"
    embedding_api_base: str = "https://apihub.agnes-ai.com/v1"
    embedding_api_key: str = ""
    vector_db_type: str = "chromadb"
    vector_db_path: str = "./chroma_db"
    top_k: int = 5
    similarity_threshold: float = 0.7
    chunk_size: int = 500
    chunk_overlap: int = 50


# ============================================================
# 全局应用配置
# ============================================================

class Settings(BaseSettings):
    """全局应用配置中心"""
    
    # ===== 应用基础 =====
    APP_NAME: str = "Car Agent API"
    VERSION: str = "0.1.0"
    DEBUG: bool = True
    ENVIRONMENT: str = "development"
    
    # ===== API密钥 =====
    AGNES_API_KEY: str = ""
    OPENAI_API_KEY: str = ""
    
    # ===== 模型供应商选择 =====
    # 可选值: "agnes_flash", "agnes_image", "agnes_video", "openai", "local"
    LLM_PROVIDER: str = "agnes_flash"      # 文本/多模态模型
    VISION_PROVIDER: str = "agnes_flash"    # 图片理解（agnes_flash本身支持）
    VIDEO_PROVIDER: str = "agnes_video"     # 视频分析
    EMBEDDING_PROVIDER: str = "agnes_flash" # Embedding模型
    
    # ===== 各供应商预设配置 =====
    agnes_flash: AgnesFlashConfig = Field(default_factory=AgnesFlashConfig)
    agnes_image: AgnesImageConfig = Field(default_factory=AgnesImageConfig)
    agnes_video: AgnesVideoConfig = Field(default_factory=AgnesVideoConfig)
    openai: OpenAIConfig = Field(default_factory=OpenAIConfig)
    local: LocalOllamaConfig = Field(default_factory=LocalOllamaConfig)
    
    # ===== 数据库 =====
    DATABASE_URL: str = "sqlite:///./car_agent.db"
    
    # ===== 存储 =====
    STORAGE_TYPE: str = "local"
    LOCAL_STORAGE_PATH: str = "./uploads"
    
    # ===== 任务队列 =====
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    
    # ===== 日志 =====
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"
    
    # ===== RAG =====
    rag: RAGConfig = Field(default_factory=RAGConfig)
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "allow"
    
    # ============================================================
    # 便捷方法：获取当前模型配置
    # ============================================================
    
    def _get_provider_config(self, provider: str):
        """根据provider名称获取对应配置对象"""
        provider_map = {
            "agnes_flash": self.agnes_flash,
            "agnes_image": self.agnes_image,
            "agnes_video": self.agnes_video,
            "openai": self.openai,
            "local": self.local,
        }
        config = provider_map.get(provider, self.agnes_flash)
        # 自动注入全局API key
        if not config.api_key:
            config.api_key = self.AGNES_API_KEY or self.OPENAI_API_KEY or ""
        return config
    
    def get_text_model(self):
        """获取文本/多模态模型配置"""
        return self._get_provider_config(self.LLM_PROVIDER)
    
    def get_vision_model(self):
        """获取图片理解模型配置"""
        return self._get_provider_config(self.VISION_PROVIDER)
    
    def get_video_model(self):
        """获取视频模型配置"""
        return self._get_provider_config(self.VIDEO_PROVIDER)


# ===== 全局单例 =====
settings = Settings()