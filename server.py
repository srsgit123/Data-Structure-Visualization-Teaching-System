import uvicorn
from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional
import mysql.connector
from mysql.connector import pooling

# ======================================
# 初始化 FastAPI
# ======================================
app = FastAPI(title="DSA文件管理服务端", version="final")

# ======================================
# 数据库配置（和你 MySQL 完全一致）
# ======================================
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "srsgitmysql",
    "database": "DSA",
    "charset": "utf8mb4"
}

# 数据库连接池
try:
    connection_pool = mysql.connector.pooling.MySQLConnectionPool(
        pool_name="mypool",
        pool_size=10,
        **DB_CONFIG
    )
except Exception as e:
    print(f"数据库连接失败：{e}")

# 获取数据库连接
def get_db():
    try:
        conn = connection_pool.get_connection()
        cursor = conn.cursor(dictionary=True)
        yield conn, cursor
    finally:
        cursor.close()
        conn.close()

# ======================================
# 请求参数模型（客户端用JSON格式传入）
# ======================================
class UserRegister(BaseModel):
    username: str
    password: str

class UserLogin(BaseModel):
    username: str
    password: str

class FileCreate(BaseModel):
    user_id: int
    filename: str
    json_content: str

# ======================================
# 工具函数：记录操作日志
# ======================================
def add_operation_log(user_id: int, content: str, ip: str, db_conn, db_cursor):
    try:
        sql = """
        INSERT INTO user_operations (user_id, operation_content, ip_address)
        VALUES (%s, %s, %s)
        """
        db_cursor.execute(sql, (user_id, content, ip))
        db_conn.commit()
    except Exception:
        db_conn.rollback()

# ======================================
# 用户相关接口
# ======================================
@app.post("/api/register", summary="用户注册")
def register(user: UserRegister, db=Depends(get_db)):
    conn, cursor = db
    try:
        cursor.execute("SELECT * FROM users WHERE username = %s", (user.username,))
        if cursor.fetchone():
            raise HTTPException(status_code=400, detail="用户名已存在")

        sql = "INSERT INTO users (username, password) VALUES (%s, %s)"
        cursor.execute(sql, (user.username, user.password))
        conn.commit()
        user_id = cursor.lastrowid

        add_operation_log(user_id, "用户注册", "127.0.0.1", conn, cursor)
        return {"code": 200, "msg": "注册成功", "user_id": user_id}
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/login", summary="用户登录")
def login(user: UserLogin, db=Depends(get_db)):
    conn, cursor = db
    cursor.execute("SELECT * FROM users WHERE username = %s AND password = %s",
                  (user.username, user.password))
    user_info = cursor.fetchone()
    if not user_info:
        raise HTTPException(status_code=401, detail="用户名或密码错误")

    user_id = user_info["user_id"]
    add_operation_log(user_id, "用户登录", "127.0.0.1", conn, cursor)
    return {"code": 200, "msg": "登录成功", "user_id": user_id, "username": user_info["username"]}

@app.get("/api/operation/{user_id}", summary="获取用户操作记录")
def get_operations(user_id: int, db=Depends(get_db)):
    conn, cursor = db
    cursor.execute("""
        SELECT op_id, operation_content, operation_time, ip_address
        FROM user_operations
        WHERE user_id = %s
        ORDER BY operation_time DESC
    """, (user_id,))
    return {"code": 200, "data": cursor.fetchall()}

# ======================================
# ✅ 文件接口（完全适配你的 user_files 表）
# ======================================
@app.post("/api/file/create", summary="创建/保存JSON文件")
def create_file(file: FileCreate, db=Depends(get_db)):
    conn, cursor = db
    try:
        sql = """
        INSERT INTO user_files (user_id, filename, json_content)
        VALUES (%s, %s, %s)
        """
        cursor.execute(sql, (file.user_id, file.filename, file.json_content))
        conn.commit()

        add_operation_log(file.user_id, f"创建文件：{file.filename}", "127.0.0.1", conn, cursor)
        return {"code": 200, "msg": "文件保存成功", "file_id": cursor.lastrowid}
    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/file/list/{user_id}", summary="获取用户所有文件列表")
def get_file_list(user_id: int, db=Depends(get_db)):
    conn, cursor = db
    cursor.execute("""
        SELECT file_id, filename, create_time, update_time
        FROM user_files
        WHERE user_id = %s
        ORDER BY create_time DESC
    """, (user_id,))
    return {"code": 200, "data": cursor.fetchall()}

@app.get("/api/file/detail/{file_id}", summary="获取单个文件JSON内容")
def get_file_detail(file_id: int, db=Depends(get_db)):
    conn, cursor = db
    cursor.execute("SELECT * FROM user_files WHERE file_id = %s", (file_id,))
    data = cursor.fetchone()
    if not data:
        raise HTTPException(status_code=404, detail="文件不存在")
    return {"code": 200, "data": data}

@app.post("/api/file/delete", summary="删除文件")
def delete_file(file_id: int, user_id: int, db=Depends(get_db)):
    conn, cursor = db
    cursor.execute("SELECT filename FROM user_files WHERE file_id=%s AND user_id=%s", (file_id, user_id))
    file_info = cursor.fetchone()
    if not file_info:
        raise HTTPException(status_code=403, detail="无权限删除该文件")

    cursor.execute("DELETE FROM user_files WHERE file_id=%s", (file_id,))
    conn.commit()
    add_operation_log(user_id, f"删除文件：{file_info['filename']}", "127.0.0.1", conn, cursor)
    return {"code": 200, "msg": "文件删除成功"}

# ======================================
# 启动服务
# ======================================
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)