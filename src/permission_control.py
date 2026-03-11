"""
权限控制模块
管理用户访问权限和文档可见性
"""

from typing import Dict, List, Optional, Set
from dataclasses import dataclass, field, asdict
from enum import Enum
import logging
import hashlib
import json
import os
from pathlib import Path

logger = logging.getLogger(__name__)


class PermissionLevel(Enum):
    """权限级别"""
    READ = "read"          # 只读
    WRITE = "write"        # 可写
    ADMIN = "admin"        # 管理员
    OWNER = "owner"        # 所有者


@dataclass
class User:
    """用户"""
    user_id: str
    username: str
    permissions: Set[str] = field(default_factory=set)
    role: PermissionLevel = PermissionLevel.READ
    
    def has_permission(self, resource: str) -> bool:
        """检查是否有资源权限"""
        if self.role == PermissionLevel.OWNER:
            return True
        return resource in self.permissions or self.role.value in self.permissions


@dataclass
class Document:
    """文档"""
    doc_id: str
    filename: str
    owner_id: str
    allowed_users: Set[str] = field(default_factory=set)
    is_public: bool = False
    
    def can_access(self, user: User) -> bool:
        """检查用户是否可访问"""
        if self.is_public:
            return True
        if user.user_id == self.owner_id:
            return True
        if user.role == PermissionLevel.ADMIN:
            return True
        return user.user_id in self.allowed_users


class PermissionController:
    """权限控制器"""
    
    def __init__(self, persist_path: Optional[str] = None):
        """
        初始化权限控制器
        
        Args:
            persist_path: 持久化文件路径（可选）
        """
        self.users: Dict[str, User] = {}
        self.documents: Dict[str, Document] = {}
        self.persist_path = persist_path or './configs/permissions.json'
        self._init_default_user()
        self._load_from_disk()
    
    def _init_default_user(self):
        """初始化默认管理员用户"""
        admin = User(
            user_id="admin",
            username="Administrator",
            role=PermissionLevel.OWNER
        )
        self.users["admin"] = admin
        logger.info("✓ 默认管理员用户已创建")
    
    def get_user(self, user_id: str) -> Optional[User]:
        """获取用户"""
        return self.users.get(user_id)
    
    def grant_permission(self, user_id: str, resource: str) -> bool:
        """
        授予用户资源权限
        
        Args:
            user_id: 用户 ID
            resource: 资源标识
        
        Returns:
            是否成功
        """
        user = self.get_user(user_id)
        if not user:
            logger.error(f"用户不存在：{user_id}")
            return False
        
        user.permissions.add(resource)
        logger.info(f"✓ 已授予 {user_id} 访问 {resource} 的权限")
        self._save_to_disk()  # 持久化
        return True
    
    def revoke_permission(self, user_id: str, resource: str) -> bool:
        """
        撤销用户资源权限
        
        Args:
            user_id: 用户 ID
            resource: 资源标识
        
        Returns:
            是否成功
        """
        user = self.get_user(user_id)
        if not user:
            logger.error(f"用户不存在：{user_id}")
            return False
        
        user.permissions.discard(resource)
        logger.info(f"✓ 已撤销 {user_id} 访问 {resource} 的权限")
        self._save_to_disk()  # 持久化
        return True
    
    def register_document(
        self,
        doc_id: str,
        filename: str,
        owner_id: str,
        is_public: bool = False
    ) -> Document:
        """
        注册文档
        
        Args:
            doc_id: 文档 ID
            filename: 文件名
            owner_id: 所有者 ID
            is_public: 是否公开
        
        Returns:
            创建的文档
        """
        doc = Document(
            doc_id=doc_id,
            filename=filename,
            owner_id=owner_id,
            is_public=is_public
        )
        self.documents[doc_id] = doc
        logger.info(f"✓ 文档已注册：{filename} (所有者：{owner_id})")
        self._save_to_disk()  # 持久化
        return doc
    
    def share_document(self, doc_id: str, user_id: str) -> bool:
        """
        分享文档给用户
        
        Args:
            doc_id: 文档 ID
            user_id: 用户 ID
        
        Returns:
            是否成功
        """
        doc = self.documents.get(doc_id)
        if not doc:
            logger.error(f"文档不存在：{doc_id}")
            return False
        
        user = self.get_user(user_id)
        if not user:
            logger.error(f"用户不存在：{user_id}")
            return False
        
        doc.allowed_users.add(user_id)
        logger.info(f"✓ 文档 {doc_id} 已分享给 {user_id}")
        self._save_to_disk()  # 持久化
        return True
    
    def can_access(self, user_id: str, doc_id: str) -> bool:
        """
        检查用户是否可访问文档
        
        Args:
            user_id: 用户 ID
            doc_id: 文档 ID
        
        Returns:
            是否可访问
        """
        user = self.get_user(user_id)
        doc = self.documents.get(doc_id)
        
        if not user or not doc:
            return False
        
        return doc.can_access(user)
    
    def filter_accessible_documents(self, user_id: str, doc_ids: List[str]) -> List[str]:
        """
        过滤用户可访问的文档
        
        Args:
            user_id: 用户 ID
            doc_ids: 文档 ID 列表
        
        Returns:
            可访问的文档 ID 列表
        """
        return [
            doc_id for doc_id in doc_ids
            if self.can_access(user_id, doc_id)
        ]
    
    def get_user_documents(self, user_id: str) -> List[Document]:
        """
        获取用户可访问的所有文档
        
        Args:
            user_id: 用户 ID
        
        Returns:
            文档列表
        """
        user = self.get_user(user_id)
        if not user:
            return []
        
        return [
            doc for doc in self.documents.values()
            if doc.can_access(user)
        ]
    
    def _save_to_disk(self):
        """持久化权限数据到磁盘"""
        try:
            # 确保目录存在
            persist_dir = os.path.dirname(self.persist_path)
            if persist_dir:
                Path(persist_dir).mkdir(parents=True, exist_ok=True)
            
            # 序列化数据
            data = {
                'users': {},
                'documents': {}
            }
            
            for user_id, user in self.users.items():
                data['users'][user_id] = {
                    'user_id': user.user_id,
                    'username': user.username,
                    'permissions': list(user.permissions),
                    'role': user.role.value
                }
            
            for doc_id, doc in self.documents.items():
                data['documents'][doc_id] = {
                    'doc_id': doc.doc_id,
                    'filename': doc.filename,
                    'owner_id': doc.owner_id,
                    'allowed_users': list(doc.allowed_users),
                    'is_public': doc.is_public
                }
            
            # 写入文件
            with open(self.persist_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            
            logger.info(f"✓ 权限数据已保存到：{self.persist_path}")
        except Exception as e:
            logger.error(f"保存权限数据失败：{e}")
    
    def _load_from_disk(self):
        """从磁盘加载权限数据"""
        if not os.path.exists(self.persist_path):
            logger.info("ℹ️ 未找到权限文件，使用默认配置")
            return
        
        try:
            # 检查文件是否为空
            if os.path.getsize(self.persist_path) == 0:
                logger.info("ℹ️ 权限文件为空，使用默认配置")
                return
            
            with open(self.persist_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # 加载用户
            for user_data in data.get('users', {}).values():
                user = User(
                    user_id=user_data['user_id'],
                    username=user_data['username'],
                    permissions=set(user_data.get('permissions', [])),
                    role=PermissionLevel(user_data.get('role', 'read'))
                )
                self.users[user.user_id] = user
            
            # 加载文档
            for doc_data in data.get('documents', {}).values():
                doc = Document(
                    doc_id=doc_data['doc_id'],
                    filename=doc_data['filename'],
                    owner_id=doc_data['owner_id'],
                    allowed_users=set(doc_data.get('allowed_users', [])),
                    is_public=doc_data.get('is_public', False)
                )
                self.documents[doc.doc_id] = doc
            
            logger.info(f"✓ 已从 {self.persist_path} 加载权限数据")
            logger.info(f"  用户数：{len(self.users)}, 文档数：{len(self.documents)}")
        except Exception as e:
            logger.error(f"加载权限数据失败：{e}")
    
    def save(self):
        """手动保存权限数据"""
        self._save_to_disk()
    
    def create_user(
        self,
        user_id: str,
        username: str,
        role: PermissionLevel = PermissionLevel.READ
    ) -> User:
        """
        创建用户
        
        Args:
            user_id: 用户 ID
            username: 用户名
            role: 角色级别
        
        Returns:
            创建的用户
        """
        if user_id in self.users:
            logger.warning(f"用户已存在：{user_id}")
            return self.users[user_id]
        
        user = User(
            user_id=user_id,
            username=username,
            role=role
        )
        self.users[user_id] = user
        logger.info(f"✓ 用户已创建：{username} ({role.value})")
        self._save_to_disk()  # 持久化
        return user


def generate_doc_id(filename: str, content: str) -> str:
    """
    生成文档 ID
    
    Args:
        filename: 文件名
        content: 文件内容
    
    Returns:
        文档 ID（哈希值）
    """
    content_hash = hashlib.md5(f"{filename}:{content}".encode()).hexdigest()
    return f"doc_{content_hash[:16]}"


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    
    controller = PermissionController()
    
    # 创建测试用户
    controller.create_user("user1", "张三", PermissionLevel.READ)
    controller.create_user("user2", "李四", PermissionLevel.WRITE)
    
    # 注册文档
    controller.register_document("doc1", "test.pdf", "admin", is_public=True)
    controller.register_document("doc2", "private.docx", "user1")
    
    # 分享文档
    controller.share_document("doc2", "user2")
    
    # 测试权限
    print(f"\nuser1 可访问 doc1: {controller.can_access('user1', 'doc1')}")
    print(f"user1 可访问 doc2: {controller.can_access('user1', 'doc2')}")
    print(f"user2 可访问 doc2: {controller.can_access('user2', 'doc2')}")
