"""测试药品数据加载功能"""
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from data.drug_dict import Drug, DrugDictLoader


def test_drug_class():
    """测试 Drug 类"""
    drug = Drug(
        code="D001",
        name="对乙酰氨基酚",
        form="片剂",
        dose="500mg",
        manufacturer="某某制药"
    )
    assert drug.code == "D001"
    assert drug.name == "对乙酰氨基酚"
    assert drug.form == "片剂"
    assert drug.dose == "500mg"
    print("✓ Drug 类测试通过")


def test_drug_dict_loader():
    """测试 DrugDictLoader 类"""
    loader = DrugDictLoader()

    # 使用相对路径加载示例数据
    data_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'drugs_sample.json')
    loader.load_from_json(data_path)

    assert loader.count() == 25
    print(f"✓ 加载了 {loader.count()} 个药品")

    # 测试获取单个药品
    drug = loader.get_drug("D001")
    assert drug is not None
    assert drug.name == "对乙酰氨基酚"
    print("✓ get_drug 测试通过")

    # 测试搜索功能
    results = loader.search_by_name("阿莫西林")
    assert len(results) > 0
    print(f"✓ search_by_name 测试通过，找到 {len(results)} 个结果")

    results = loader.search_by_form("片剂")
    assert len(results) > 0
    print(f"✓ search_by_form 测试通过，找到 {len(results)} 个结果")

    # 测试获取所有药品
    all_drugs = loader.get_all_drugs()
    assert len(all_drugs) == 25
    print("✓ get_all_drugs 测试通过")


def test_drug_to_dict():
    """测试 Drug.to_dict()"""
    drug = Drug(
        code="D001",
        name="对乙酰氨基酚",
        form="片剂",
        dose="500mg",
        manufacturer="某某制药"
    )
    d = drug.to_dict()
    assert d["code"] == "D001"
    assert d["name"] == "对乙酰氨基酚"
    print("✓ to_dict 测试通过")


if __name__ == "__main__":
    print("开始测试药品数据加载功能...\n")
    test_drug_class()
    test_drug_to_dict()
    test_drug_dict_loader()
    print("\n所有测试通过！")
