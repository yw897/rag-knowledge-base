"""
Permission Control 模块单元测试
"""

import unittest
import tempfile
import os
import json
import sys
from pathlib import Path

# 添加 src 到路径
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from permission_control import PermissionController, PermissionLevel, User, Document


class TestPermissionController(unittest.TestCase):
    """权限控制器测试"""
    
    def setUp(self):
        """设置测试夹具"""
        # 创建临时文件用于持久化测试
        self.temp_file = tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json')
        self.temp_path = self.temp_file.name
        self.temp_file.close()
        self.controller = PermissionController(persist_path=self.temp_path)
    
    def tearDown(self):
        """清理临时文件"""
        if os.path.exists(self.temp_path):
            os.unlink(self.temp_path)
    
    def test_init_default_user(self):
        """测试默认管理员用户创建"""
        admin = self.controller.get_user("admin")
        self.assertIsNotNone(admin)
        self.assertEqual(admin.role, PermissionLevel.OWNER)
    
    def test_create_user(self):
        """测试创建用户"""
        user = self.controller.create_user("user1", "张三", PermissionLevel.READ)
        self.assertEqual(user.user_id, "user1")
        self.assertEqual(user.username, "张三")
        self.assertEqual(user.role, PermissionLevel.READ)
    
    def test_create_duplicate_user(self):
        """测试创建重复用户"""
        self.controller.create_user("user1", "张三")
        user = self.controller.create_user("user1", "李四")
        self.assertEqual(user.username, "张三")  # 返回已存在的用户
    
    def test_grant_permission(self):
        """测试授予权限"""
        self.controller.create_user("user1", "张三")
        result = self.controller.grant_permission("user1", "doc1")
        self.assertTrue(result)
        
        user = self.controller.get_user("user1")
        self.assertIn("doc1", user.permissions)
    
    def test_revoke_permission(self):
        """测试撤销权限"""
        self.controller.create_user("user1", "张三")
        self.controller.grant_permission("user1", "doc1")
        
        result = self.controller.revoke_permission("user1", "doc1")
        self.assertTrue(result)
        
        user = self.controller.get_user("user1")
        self.assertNotIn("doc1", user.permissions)
    
    def test_register_document(self):
        """测试注册文档"""
        doc = self.controller.register_document("doc1", "test.pdf", "admin")
        self.assertEqual(doc.doc_id, "doc1")
        self.assertEqual(doc.filename, "test.pdf")
        self.assertTrue(doc.is_public is False)
    
    def test_share_document(self):
        """测试分享文档"""
        self.controller.create_user("user1", "张三")
        self.controller.register_document("doc1", "test.pdf", "admin")
        
        result = self.controller.share_document("doc1", "user1")
        self.assertTrue(result)
        
        doc = self.controller.documents.get("doc1")
        self.assertIn("user1", doc.allowed_users)
    
    def test_can_access_public_doc(self):
        """测试访问公开文档"""
        self.controller.create_user("user1", "张三")
        self.controller.register_document("doc1", "test.pdf", "admin", is_public=True)
        
        self.assertTrue(self.controller.can_access("user1", "doc1"))
    
    def test_can_access_private_doc(self):
        """测试访问私有文档"""
        self.controller.create_user("user1", "张三")
        self.controller.register_document("doc1", "test.pdf", "admin")
        
        # 未分享时不能访问
        self.assertFalse(self.controller.can_access("user1", "doc1"))
        
        # 分享后可以访问
        self.controller.share_document("doc1", "user1")
        self.assertTrue(self.controller.can_access("user1", "doc1"))
    
    def test_persistence(self):
        """测试持久化功能"""
        # 创建用户和文档
        self.controller.create_user("user1", "张三", PermissionLevel.WRITE)
        self.controller.register_document("doc1", "test.pdf", "admin", is_public=True)
        self.controller.share_document("doc1", "user1")
        
        # 验证文件已创建
        self.assertTrue(os.path.exists(self.temp_path))
        
        # 加载新控制器实例
        new_controller = PermissionController(persist_path=self.temp_path)
        
        # 验证数据已恢复
        user = new_controller.get_user("user1")
        self.assertIsNotNone(user)
        self.assertEqual(user.username, "张三")
        self.assertEqual(user.role, PermissionLevel.WRITE)
        
        doc = new_controller.documents.get("doc1")
        self.assertIsNotNone(doc)
        self.assertIn("user1", doc.allowed_users)


class TestDocument(unittest.TestCase):
    """Document 类测试"""
    
    def test_can_access_owner(self):
        """测试所有者访问"""
        doc = Document("doc1", "test.pdf", "user1")
        owner = User("user1", "所有者")
        self.assertTrue(doc.can_access(owner))
    
    def test_can_access_admin(self):
        """测试管理员访问"""
        doc = Document("doc1", "test.pdf", "user1")
        admin = User("user2", "管理员", role=PermissionLevel.ADMIN)
        self.assertTrue(doc.can_access(admin))
    
    def test_can_access_public(self):
        """测试公开文档访问"""
        doc = Document("doc1", "test.pdf", "user1", is_public=True)
        user = User("user2", "普通用户")
        self.assertTrue(doc.can_access(user))


if __name__ == '__main__':
    unittest.main()
