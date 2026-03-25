# 实现 登陆与注册 个人信息同步
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import mysql.connector
from mysql.connector import Error
import hashlib
from encode_and_decode import encrypt_password, decrypt_password

app = FastAPI()

# 允许跨域请求
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 数据库配置
db_config = {
    'host': 'localhost',
    'user': 'root',  # 替换为您的MySQL用户名
    'password': 'cxx10101',  # 替换为您的MySQL密码
    'database': 'medchat'  # 替换为您的数据库名
}

# 用户模型
class User(BaseModel):
    username: str
    password: str

# 创建数据库连接
def create_connection():
    try:
        connection = mysql.connector.connect(**db_config)
        return connection
    except Error as e:
        print(f"数据库连接错误: {e}")
        return None

# 初始化数据库表
def init_db():
    connection = create_connection()
    if connection:
        try:
            cursor = connection.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    username VARCHAR(255) UNIQUE NOT NULL,
                    password VARCHAR(255) NOT NULL,
                    name VARCHAR(255),
                    age INT,
                    gender VARCHAR(50),
                    phone VARCHAR(50),
                    address VARCHAR(255)
                )
            """)
            connection.commit()
            print("数据库表初始化成功")
        except Error as e:
            print(f"数据库初始化错误: {e}")
        finally:
            if connection.is_connected():
                cursor.close()
                connection.close()

# 密码加密
def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()

# 密码加密
def encrypt_password_for_storage(password: str) -> str:
    return encrypt_password(password)

# 新增解密函数
def decrypt_password_from_storage(encrypted_password: str) -> str:
    return decrypt_password(encrypted_password)


# 用户注册
@app.post("/register")
async def register(user: User):
    connection = create_connection()
    if not connection:
        raise HTTPException(status_code=500, detail="数据库连接失败")
    
    try:
        cursor = connection.cursor()
        
        # 检查用户名是否已存在
        cursor.execute("SELECT id FROM users WHERE username = %s", (user.username,))
        if cursor.fetchone():
            raise HTTPException(status_code=400, detail="用户名已存在")
        
        # 插入新用户
        
        encrypt_password_  = encrypt_password_for_storage(user.password)
        cursor.execute(
            "INSERT INTO users (username, password) VALUES (%s, %s)",
            (user.username, encrypt_password_)
        )
        connection.commit()
        
        return {"message": "注册成功"}
        
    except Error as e:
        raise HTTPException(status_code=500, detail=f"数据库错误: {e}")
    finally:
        if connection.is_connected():
            cursor.close()
            connection.close()

@app.post("/login")
async def login(user: User):
    connection = create_connection()
    if not connection:
        raise HTTPException(status_code=500, detail="数据库连接失败")
    
    try:
        cursor = connection.cursor()
        
        # 查找用户
        cursor.execute("SELECT id, password FROM users WHERE username = %s", (user.username,))
        result = cursor.fetchone()
        
        if not result:
            raise HTTPException(status_code=400, detail="账号未注册")
        
        # 获取存储的加密密码
        user_id, stored_encrypted_password = result
        
        # 解密存储的密码
        try:
            stored_password = decrypt_password_from_storage(stored_encrypted_password)
        except Exception as e:
            raise HTTPException(status_code=500, detail="密码解密失败")
        
        # 比较密码
        if user.password != stored_password:
            raise HTTPException(status_code=400, detail="密码不正确")
        
        return {"message": "登录成功", "user_id": user_id}
        
    except Error as e:
        raise HTTPException(status_code=500, detail=f"数据库错误: {e}")
    finally:
        if connection.is_connected():
            cursor.close()
            connection.close()

from typing import Optional

class UserInfo(BaseModel):
    name: Optional[str] = None
    age: Optional[int] = None
    gender: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None

@app.get("/get_user/{user_id}")
async def get_user(user_id: int):
    connection = create_connection()
    if not connection:
        raise HTTPException(status_code=500, detail="数据库连接失败")
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT id, username, name, age, gender, phone, address FROM users WHERE id = %s", (user_id,))
        result = cursor.fetchone()
        if not result:
            raise HTTPException(status_code=404, detail="用户不存在")
        return result
    finally:
        cursor.close()
        connection.close()

@app.put("/update_user/{user_id}")
async def update_user(user_id: int, user_info: UserInfo):
    connection = create_connection()
    if not connection:
        raise HTTPException(status_code=500, detail="数据库连接失败")
    try:
        cursor = connection.cursor()
        cursor.execute("""
            UPDATE users SET name=%s, age=%s, gender=%s, phone=%s, address=%s
            WHERE id=%s
        """, (user_info.name, user_info.age, user_info.gender, user_info.phone, user_info.address, user_id))
        connection.commit()
        return {"message": "用户信息更新成功"}
    finally:
        cursor.close()
        connection.close()



# 启动时初始化数据库
@app.on_event("startup")
async def startup_event():
    init_db()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)