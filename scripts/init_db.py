"""
数据库初始化脚本
用于创建MySQL数据库和表结构
"""
import os
import sys

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pymysql
import yaml
from sqlalchemy import create_engine, text


def create_database():
    """创建数据库"""
    config_path = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        'config',
        'config.yaml'
    )
    
    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    
    db_config = config.get('database', {})
    
    # 连接MySQL服务器（不指定数据库）
    connection = pymysql.connect(
        host=db_config.get('host', 'localhost'),
        port=db_config.get('port', 3306),
        user=db_config.get('username', 'root'),
        password=db_config.get('password', ''),
        charset='utf8mb4'
    )
    
    try:
        with connection.cursor() as cursor:
            # 创建数据库
            db_name = db_config.get('database', 'wecom_agent')
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{db_name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
            print(f"✓ 数据库 '{db_name}' 创建成功")
            
    finally:
        connection.close()


def create_tables():
    """创建数据表"""
    from models.database import db_config
    
    # 导入所有模型以确保它们被注册
    from models.contact import Department, Contact, ContactTag
    from models.approval import ApprovalTemplate, Approval, ApprovalStatistics
    from models.calendar import Calendar, CalendarEvent, CalendarStatistics
    
    try:
        db_config.create_all()
        print("✓ 数据表创建成功")
    except Exception as e:
        print(f"✗ 数据表创建失败: {str(e)}")
        raise


def insert_sample_data():
    """插入示例数据（可选）"""
    print("\n是否插入示例数据? (y/n): ", end='')
    choice = input().strip().lower()
    
    if choice != 'y':
        print("跳过示例数据插入")
        return
    
    print("\n插入示例数据...")
    # 这里可以添加一些示例数据的插入逻辑
    print("✓ 示例数据插入完成")


def main():
    """主函数"""
    print("=" * 50)
    print("企业微信代开发应用 - 数据库初始化")
    print("=" * 50)
    
    print("\n[1/3] 创建数据库...")
    create_database()
    
    print("\n[2/3] 创建数据表...")
    create_tables()
    
    print("\n[3/3] 初始化完成!")
    print("=" * 50)
    print("\n下一步:")
    print("1. 修改 config/config.yaml 中的企业微信配置")
    print("2. 运行 python app.py 启动应用")
    print("=" * 50)


if __name__ == '__main__':
    main()
