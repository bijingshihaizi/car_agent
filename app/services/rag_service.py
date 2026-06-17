"""
RAG 检索增强生成服务
基于 ChromaDB + 历史成交数据，为AI评估提供真实市场行情参考
"""
import os
import json
import chromadb
from chromadb.utils import embedding_functions
from typing import List, Dict, Any, Optional


class RAGService:
    """
    二手车历史成交价 RAG 服务
    
    职责：
    1. 存储历史成交记录（向量化）
    2. 根据车辆信息检索相似成交案例
    3. 生成市场行情参考文本
    """
    
    def __init__(self, persist_dir: str = "./chroma_db"):
        self.persist_dir = persist_dir
        os.makedirs(persist_dir, exist_ok=True)
        
        # 初始化 ChromaDB 客户端（持久化模式）
        self._client = chromadb.PersistentClient(path=persist_dir)
        
        # 嵌入函数（免费本地模型，不需要API key）
        self._embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name="all-MiniLM-L6-v2"  # 轻量级，适配老电脑
        )
        
        # 获取或创建集合
        self._collection = self._client.get_or_create_collection(
            name="vehicle_sales_history",
            embedding_function=self._embedding_fn,
            metadata={"description": "二手车历史成交记录"}
        )
        
        # 如果没有数据，初始化示例数据
        if self._collection.count() == 0:
            self._init_sample_data()
        
        print(f"[RAG] 初始化完成，共 {self._collection.count()} 条历史记录")

        # 初始化保养知识库集合
        self._maintenance_collection = self._client.get_or_create_collection(
            name="maintenance_knowledge",
            embedding_function=self._embedding_fn,
            metadata={"description": "保养知识库"}
        )
        if self._maintenance_collection.count() == 0:
            self._init_maintenance_data()
    
    def _init_sample_data(self):
        """初始化示例成交数据（后续可替换为真实数据库）"""
        sample_records = [
            {
                "id": "sale_001",
                "brand": "宝马", "model": "1系 118i", "year": 2010,
                "mileage": 80000, "condition": "C",
                "price": 31000, "date": "2024-11-15",
                "location": "长春", "color": "白色",
                "notes": "前保险杠更换，右后门喷漆，过户2次"
            },
            {
                "id": "sale_002", 
                "brand": "宝马", "model": "1系 120i", "year": 2011,
                "mileage": 72000, "condition": "B",
                "price": 42000, "date": "2024-12-02",
                "location": "沈阳", "color": "白色",
                "notes": "全程4S店保养，原版原漆"
            },
            {
                "id": "sale_003",
                "brand": "宝马", "model": "1系 116i", "year": 2010,
                "mileage": 95000, "condition": "D",
                "price": 22000, "date": "2024-10-28",
                "location": "哈尔滨", "color": "灰色",
                "notes": "发动机大修过，底盘锈蚀，过户3次"
            },
            {
                "id": "sale_004",
                "brand": "宝马", "model": "1系 118i", "year": 2012,
                "mileage": 65000, "condition": "B",
                "price": 48000, "date": "2024-12-20",
                "location": "大连", "color": "白色",
                "notes": "女士一手车，内饰极新，4S店记录齐全"
            },
            {
                "id": "sale_005",
                "brand": "宝马", "model": "1系 120i", "year": 2010,
                "mileage": 88000, "condition": "C",
                "price": 35000, "date": "2024-11-08",
                "location": "长春", "color": "蓝色",
                "notes": "左前翼子板钣金，轮毂剐蹭，过户1次"
            },
            {
                "id": "sale_006",
                "brand": "奔驰", "model": "C200", "year": 2012,
                "mileage": 78000, "condition": "B",
                "price": 55000, "date": "2024-12-10",
                "location": "北京", "color": "黑色",
                "notes": "公司户，全程4S店，无事故"
            },
            {
                "id": "sale_007",
                "brand": "奥迪", "model": "A4L 2.0T", "year": 2011,
                "mileage": 90000, "condition": "C",
                "price": 50000, "date": "2024-11-25",
                "location": "天津", "color": "白色",
                "notes": "烧机油，天窗漏水，过户2次"
            },
            {
                "id": "sale_008",
                "brand": "宝马", "model": "3系 320i", "year": 2010,
                "mileage": 85000, "condition": "B",
                "price": 62000, "date": "2024-12-05",
                "location": "上海", "color": "白色",
                "notes": "全程记录，零事故，内饰保养好"
            },
        ]
        
        for record in sample_records:
            # 构建可检索的文本描述
            doc_text = (
                f"{record['brand']} {record['model']} {record['year']}年 "
                f"{record['color']} 里程{record['mileage']}km "
                f"车况{record['condition']}级 成交价{record['price']}元 "
                f"{record['notes']} {record['location']}"
            )
            
            self._collection.add(
                ids=[record["id"]],
                documents=[doc_text],
                metadatas=[{
                    "brand": record["brand"],
                    "model": record["model"],
                    "year": record["year"],
                    "price": record["price"],
                    "condition": record["condition"],
                    "mileage": record["mileage"],
                    "location": record["location"],
                    "date": record["date"],
                }]
            )
        
        print(f"[RAG] 已初始化 {len(sample_records)} 条示例成交数据")
    
    def search_similar(
        self, 
        brand: str, 
        model: str, 
        year: Optional[int] = None,
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """
        检索相似车辆的历史成交记录
        
        参数:
            brand: 品牌
            model: 车型
            year: 年份
            top_k: 返回条数
        
        返回:
            相似成交记录列表
        """
        # 构建查询文本
        query_parts = [f"{brand} {model}"]
        if year:
            query_parts.append(f"{year}年")
        query = " ".join(query_parts)
        
        # 向量检索
        results = self._collection.query(
            query_texts=[query],
            n_results=top_k,
        )
        
        # 格式化结果
        records = []
        if results["ids"] and results["ids"][0]:
            for i, doc_id in enumerate(results["ids"][0]):
                metadata = results["metadatas"][0][i] if results["metadatas"] else {}
                distance = results["distances"][0][i] if results["distances"] else 0
                
                records.append({
                    "id": doc_id,
                    "brand": metadata.get("brand", ""),
                    "model": metadata.get("model", ""),
                    "year": metadata.get("year", 0),
                    "price": metadata.get("price", 0),
                    "condition": metadata.get("condition", ""),
                    "mileage": metadata.get("mileage", 0),
                    "location": metadata.get("location", ""),
                    "date": metadata.get("date", ""),
                    "similarity_score": round(1 - distance, 3) if distance else 0,
                })
        
        return records
    
    def generate_market_context(self, records: List[Dict[str, Any]]) -> str:
        """
        根据检索结果生成市场行情参考文本
        
        参数:
            records: 相似成交记录列表
        
        返回:
            格式化的市场行情文本，可直接注入评估提示词
        """
        if not records:
            return "暂无相似车型的历史成交数据。"
        
        # 计算统计信息
        prices = [r["price"] for r in records if r["price"] > 0]
        if not prices:
            return "暂无有效价格数据。"
        
        avg_price = sum(prices) / len(prices)
        min_price = min(prices)
        max_price = max(prices)
        
        context = "## 📊 市场行情参考（相似车型历史成交记录）\n\n"
        context += f"**统计摘要**：共找到 {len(records)} 条相似成交记录\n"
        context += f"- 平均成交价：**{avg_price/10000:.1f}万元**\n"
        context += f"- 价格区间：{min_price/10000:.1f}万 ~ {max_price/10000:.1f}万\n\n"
        
        context += "**详细记录**：\n"
        for i, record in enumerate(records, 1):
            context += (
                f"{i}. {record['brand']} {record['model']} {record['year']}年 "
                f"| {record['location']} | 车况{record['condition']}级 "
                f"| 里程{record['mileage']}km "
                f"| **成交价：{record['price']/10000:.2f}万** "
                f"| 日期：{record['date']}\n"
            )
        
        context += "\n请结合以上真实市场数据，给出合理的估价。"
        return context


    def _init_maintenance_data(self):
        """初始化保养知识库"""
        from app.data.maintenance_knowledge import MAINTENANCE_DOCS
        
        for doc in MAINTENANCE_DOCS:
            self._maintenance_collection.add(
                ids=[doc["id"]],
                documents=[doc["content"]],
                metadatas=[{
                    "brand": doc["brand"],
                    "category": doc["category"],
                }]
            )
        print(f"[RAG] 已初始化 {len(MAINTENANCE_DOCS)} 条保养知识")
    
    def search_maintenance(
        self,
        brand: str,
        query: str = "",
        top_k: int = 5,
    ) -> List[Dict[str, Any]]:
        """
        检索保养知识
        
        参数:
            brand: 车辆品牌
            query: 具体问题
            top_k: 返回条数
        
        返回:
            保养知识列表
        """
        search_text = f"{brand} {query}".strip()
        
        results = self._maintenance_collection.query(
            query_texts=[search_text],
            n_results=top_k,
        )
        
        records = []
        if results["ids"] and results["ids"][0]:
            for i, doc_id in enumerate(results["ids"][0]):
                metadata = results["metadatas"][0][i] if results["metadatas"] else {}
                document = results["documents"][0][i] if results["documents"] else ""
                records.append({
                    "id": doc_id,
                    "brand": metadata.get("brand", ""),
                    "category": metadata.get("category", ""),
                    "content": document.strip(),
                })
        
        return records

# 全局单例
rag_service = RAGService()