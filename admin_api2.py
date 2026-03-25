from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import mysql.connector
from mysql.connector import Error
from typing import List, Optional, Dict, Any

app = FastAPI()

# 允许跨域请求
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 数据库配置（与原有配置相同）
db_config = {
    'host': 'localhost',
    'user': 'root',
    'password': 'cxx10101',
    'database': 'medchat'
}

# 创建数据库连接
def create_connection():
    try:
        connection = mysql.connector.connect(**db_config)
        return connection
    except Error as e:
        print(f"数据库连接错误: {e}")
        return None

# 用户信息模型
class UserInfo(BaseModel):
    id: int
    username: str
    name: Optional[str] = None
    age: Optional[int] = None
    gender: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    health_status: str = "未知"  # 默认值

# 聊天消息模型
class ChatMessage(BaseModel):
    id: str
    role: str
    content: str
    timestamp: int

# 用户详情响应模型
class UserDetailResponse(BaseModel):
    user_info: UserInfo
    chat_messages: List[ChatMessage]

# 分页响应模型
class UserListResponse(BaseModel):
    users: List[UserInfo]
    total_count: int
    has_more: bool

# 获取用户列表（支持分页）
@app.get("/admin/users", response_model=UserListResponse)
async def get_users(limit: int = 10, offset: int = 0):
    connection = create_connection()
    if not connection:
        raise HTTPException(status_code=500, detail="数据库连接失败")
    
    try:
        cursor = connection.cursor(dictionary=True)
        
        # 获取总用户数
        cursor.execute("SELECT COUNT(*) as total FROM users")
        total_count = cursor.fetchone()['total']
        
        # 获取分页用户数据
        cursor.execute("""
            SELECT id, username, name, age, gender, phone, address 
            FROM users 
            ORDER BY id 
            LIMIT %s OFFSET %s
        """, (limit, offset))
        
        users = cursor.fetchall()
        
        # 添加健康状态字段（默认为"未知"）
        for user in users:
            user['health_status'] = "未知"
        
        # 检查是否还有更多数据
        has_more = (offset + limit) < total_count
        
        return {
            "users": users,
            "total_count": total_count,
            "has_more": has_more
        }
        
    except Error as e:
        raise HTTPException(status_code=500, detail=f"数据库错误: {e}")
    finally:
        if connection.is_connected():
            cursor.close()
            connection.close()

# 获取用户详情和聊天记录
@app.get("/admin/users/{user_id}/details", response_model=UserDetailResponse)
async def get_user_details(user_id: int):
    connection = create_connection()
    if not connection:
        raise HTTPException(status_code=500, detail="数据库连接失败")
    
    try:
        cursor = connection.cursor(dictionary=True)
        
        # 获取用户基本信息
        cursor.execute("""
            SELECT id, username, name, age, gender, phone, address 
            FROM users 
            WHERE id = %s
        """, (user_id,))
        
        user_info = cursor.fetchone()
        if not user_info:
            raise HTTPException(status_code=404, detail="用户不存在")
        
        # 添加健康状态字段
        user_info['health_status'] = "未知"
        
        # 获取用户的会话ID
        cursor.execute("""
            SELECT id 
            FROM conversations 
            WHERE user_id = %s
        """, (user_id,))
        
        conversations = cursor.fetchall()
        conversation_ids = [conv['id'] for conv in conversations]
        
        # 获取最近10条聊天记录
        chat_messages = []
        if conversation_ids:
            placeholders = ', '.join(['%s'] * len(conversation_ids))
            cursor.execute(f"""
                SELECT id, role, content, timestamp 
                FROM messages 
                WHERE conversation_id IN ({placeholders}) 
                ORDER BY timestamp DESC 
                LIMIT 10
            """, tuple(conversation_ids))
            
            chat_messages = cursor.fetchall()
        
        return {
            "user_info": user_info,
            "chat_messages": chat_messages
        }
        
    except Error as e:
        raise HTTPException(status_code=500, detail=f"数据库错误: {e}")
    finally:
        if connection.is_connected():
            cursor.close()
            connection.close()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002)