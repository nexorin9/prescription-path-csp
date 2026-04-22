"""
测试药物相互作用查询功能
"""

import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src', 'data'))

from drug_interaction import InteractionDictLoader, InteractionType


def test_load_interactions():
    """测试加载相互作用数据"""
    loader = InteractionDictLoader()
    data_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'interactions_sample.json')
    loader.load_from_json(data_path)

    assert loader.count() == 18, f"期望18条相互作用，实际{loader.count()}"
    print(f"✓ 加载了 {loader.count()} 条相互作用数据")


def test_find_interactions():
    """测试查询指定药品的相互作用"""
    loader = InteractionDictLoader()
    data_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'interactions_sample.json')
    loader.load_from_json(data_path)

    # 查询对乙酰氨基酚(D001)的相互作用
    interactions = loader.find_interactions("D001")
    assert len(interactions) >= 2, "对乙酰氨基酚应有2条以上相互作用"

    # 验证包含与布洛芬(D002)的相互作用
    found = False
    for i in interactions:
        if i.drug_b == "D002" or i.drug_a == "D002":
            found = True
            assert i.interaction_type == InteractionType.CAUTION
            break
    assert found, "应找到对乙酰氨基酚与布洛芬的相互作用"
    print(f"✓ 查询到 D001 的 {len(interactions)} 条相互作用")


def test_find_interaction_between_two():
    """测试查询两个药品之间的相互作用"""
    loader = InteractionDictLoader()
    data_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'interactions_sample.json')
    loader.load_from_json(data_path)

    # 查询阿莫西林(D003)与头孢克肟(D004)的相互作用
    interaction = loader.find_interaction("D003", "D004")
    assert interaction is not None, "应找到阿莫西林与头孢克肟的相互作用"
    assert interaction.interaction_type == InteractionType.WARNING
    print(f"✓ 找到 D003-D004 相互作用: {interaction.description}")


def test_find_contraindicated():
    """测试查询禁忌相互作用"""
    loader = InteractionDictLoader()
    data_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'interactions_sample.json')
    loader.load_from_json(data_path)

    # 清开灵(D023)有禁忌相互作用
    contraindicated = loader.find_contraindicated("D023")
    assert len(contraindicated) >= 1, "清开灵应有至少1条禁忌相互作用"
    print(f"✓ 找到 D023 的 {len(contraindicated)} 条禁忌相互作用")


def test_check_compatibility():
    """测试检查一组药品的兼容性"""
    loader = InteractionDictLoader()
    data_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'interactions_sample.json')
    loader.load_from_json(data_path)

    # 检查阿莫西林、左氧氟沙星、阿奇霉素三药联用
    drug_list = ["D003", "D005", "D006"]
    interactions = loader.check_compatibility(drug_list)

    # D003-D005 是禁忌，D005-D006 是警告
    assert len(interactions) == 2, f"应找到2条相互作用，实际{len(interactions)}"
    print(f"✓ 三药联用检测到 {len(interactions)} 条相互作用")


if __name__ == "__main__":
    test_load_interactions()
    test_find_interactions()
    test_find_interaction_between_two()
    test_find_contraindicated()
    test_check_compatibility()
    print("\n所有测试通过！")