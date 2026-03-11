#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
运行所有测试
"""

import unittest
import sys
from pathlib import Path

# 添加 src 到路径
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

if __name__ == '__main__':
    # 发现并运行所有测试
    test_loader = unittest.TestLoader()
    test_suite = test_loader.discover(start_dir=Path(__file__).parent, pattern='test_*.py')
    
    # 运行测试
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(test_suite)
    
    # 输出总结
    print("\n" + "=" * 60)
    print(f"测试完成：{result.testsRun} 个测试")
    print(f"成功：{result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"失败：{len(result.failures)}")
    print(f"错误：{len(result.errors)}")
    print("=" * 60)
    
    # 返回退出码
    sys.exit(0 if result.wasSuccessful() else 1)
