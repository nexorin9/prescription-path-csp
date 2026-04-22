"""测试患者信息数据模型"""
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from data.patient import (
    Diagnosis, AllergyRecord, CurrentMedication, PatientProfile,
    PatientProfileLoader
)


def test_diagnosis_class():
    """测试 Diagnosis 类"""
    diagnosis = Diagnosis(
        code="I10",
        name="原发性高血压",
        is_chronic=True,
        is_contraindicated_drugs=["D001"]
    )
    assert diagnosis.code == "I10"
    assert diagnosis.name == "原发性高血压"
    assert diagnosis.is_chronic is True
    assert "D001" in diagnosis.is_contraindicated_drugs
    print("✓ Diagnosis 类测试通过")


def test_allergy_record_class():
    """测试 AllergyRecord 类"""
    allergy = AllergyRecord(
        drug_code="D003",
        reaction_type="皮疹",
        severity=6
    )
    assert allergy.drug_code == "D003"
    assert allergy.reaction_type == "皮疹"
    assert allergy.severity == 6
    print("✓ AllergyRecord 类测试通过")


def test_current_medication_class():
    """测试 CurrentMedication 类"""
    medication = CurrentMedication(
        drug_code="D007",
        dose="5mg",
        frequency="每日1次",
        start_date="2024-01-01"
    )
    assert medication.drug_code == "D007"
    assert medication.dose == "5mg"
    assert medication.frequency == "每日1次"
    print("✓ CurrentMedication 类测试通过")


def test_patient_profile_class():
    """测试 PatientProfile 类"""
    patient = PatientProfile(
        id="P001",
        name="张三",
        diagnoses=[
            Diagnosis(code="I10", name="原发性高血压", is_chronic=True)
        ],
        allergies=[
            AllergyRecord(drug_code="D003", reaction_type="皮疹", severity=6)
        ],
        current_medications=[
            CurrentMedication(drug_code="D007", dose="5mg", frequency="每日1次", start_date="2024-01-01")
        ]
    )
    assert patient.id == "P001"
    assert patient.name == "张三"
    assert len(patient.diagnoses) == 1
    assert len(patient.allergies) == 1
    assert len(patient.current_medications) == 1

    # 测试辅助方法
    assert "D003" in patient.get_allergy_drug_codes()
    assert "D007" in patient.get_current_drug_codes()
    print("✓ PatientProfile 类测试通过")


def test_patient_profile_loader():
    """测试 PatientProfileLoader 类"""
    loader = PatientProfileLoader()

    data_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'patients_sample.json')
    loader.load_from_json(data_path)

    assert loader.count() == 5
    print(f"✓ 加载了 {loader.count()} 个患者档案")

    # 测试获取单个患者
    patient = loader.get_patient("P001")
    assert patient is not None
    assert patient.name == "张三"
    print("✓ get_patient 测试通过")

    # 测试获取所有患者
    all_patients = loader.get_all_patients()
    assert len(all_patients) == 5
    print("✓ get_all_patients 测试通过")


def test_patient_profile_methods():
    """测试 PatientProfile 辅助方法"""
    loader = PatientProfileLoader()
    data_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'patients_sample.json')
    loader.load_from_json(data_path)

    patient = loader.get_patient("P001")
    assert patient is not None

    # 测试 get_allergy_drug_codes
    allergy_codes = patient.get_allergy_drug_codes()
    assert "D003" in allergy_codes
    print("✓ get_allergy_drug_codes 测试通过")

    # 测试 get_current_drug_codes
    current_codes = patient.get_current_drug_codes()
    assert "D007" in current_codes
    print("✓ get_current_drug_codes 测试通过")


def test_patient_to_dict():
    """测试 PatientProfile.to_dict()"""
    patient = PatientProfile(
        id="P001",
        name="张三",
        diagnoses=[
            Diagnosis(code="I10", name="原发性高血压", is_chronic=True)
        ],
        allergies=[
            AllergyRecord(drug_code="D003", reaction_type="皮疹", severity=6)
        ],
        current_medications=[
            CurrentMedication(drug_code="D007", dose="5mg", frequency="每日1次", start_date="2024-01-01")
        ]
    )
    d = patient.to_dict()
    assert d["id"] == "P001"
    assert d["name"] == "张三"
    assert len(d["diagnoses"]) == 1
    print("✓ to_dict 测试通过")


if __name__ == "__main__":
    print("开始测试患者信息数据模型...\n")
    test_diagnosis_class()
    test_allergy_record_class()
    test_current_medication_class()
    test_patient_profile_class()
    test_patient_profile_loader()
    test_patient_profile_methods()
    test_patient_to_dict()
    print("\n所有测试通过！")