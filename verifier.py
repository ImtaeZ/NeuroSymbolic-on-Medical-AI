from z3 import And, Bool, Or, Real, Solver, sat

def run_clinical_safety_verifier(patient_data):
    """
    ประเมินกฎความปลอดภัยเวชปฏิบัติทางการแพทย์โดยใช้ระบบ Z3 SMT Solver
    ส่งคืนค่าผลการพิสูจน์เชิงตรรกะและรายละเอียดของการฝ่าฝืนกฎ
    """
    s = Solver()

    # 1. นิยามตัวแปรทางคลินิก (Clinical Variables)
    Ibuprofen = Bool('Ibuprofen')
    Naproxen = Bool('Naproxen')
    Warfarin = Bool('Warfarin')
    Metformin = Bool('Metformin')
    Amoxicillin = Bool('Amoxicillin')
    Pseudoephedrine = Bool('Pseudoephedrine')

    PenicillinAllergy = Bool('PenicillinAllergy')
    eGFR = Real('eGFR')
    SystolicBP = Real('SystolicBP')

    # 2. ป้อนข้อมูลผู้ป่วยที่ถูกสกัดมาจากภาษาธรรมชาติเข้าสู่ระบบ Z3
    prescribed_list = [d.lower() for d in patient_data.get("prescribed_drugs", []) if d is not None]
    s.add(Ibuprofen == ("ibuprofen" in prescribed_list))
    s.add(Naproxen == ("naproxen" in prescribed_list))
    s.add(Warfarin == ("warfarin" in prescribed_list))
    s.add(Metformin == ("metformin" in prescribed_list))
    s.add(Amoxicillin == ("amoxicillin" in prescribed_list))
    s.add(Pseudoephedrine == ("pseudoephedrine" in prescribed_list))

    allergies_list = [a.lower() for a in patient_data.get("allergies", []) if a is not None]
    s.add(PenicillinAllergy == ("penicillin" in allergies_list))

    # ปรับปรุงโครงสร้างเพื่อป้องกันการส่ง None เข้า float()
    raw_egfr = patient_data.get("egfr")
    val_egfr = float(raw_egfr) if raw_egfr is not None else 90.0
    s.add(eGFR == val_egfr)

    raw_bp = patient_data.get("systolic_bp")
    val_bp = float(raw_bp) if raw_bp is not None else 120.0
    s.add(SystolicBP == val_bp)

    # 3. กำหนดกฎเกณฑ์ข้อห้ามทางการแพทย์ (Clinical Practice Guidelines Rules)
    nsaid_prescribed = Or(Ibuprofen, Naproxen)
    ddi_violation = And(nsaid_prescribed, Warfarin)
    renal_violation = And(Metformin, eGFR < 30.0)
    allergy_violation = And(PenicillinAllergy, Amoxicillin)
    cardio_violation = And(Pseudoephedrine, SystolicBP >= 160.0)

    safety_violation = Bool('safety_violation')
    s.add(safety_violation == Or(ddi_violation, renal_violation, allergy_violation, cardio_violation))
    s.add(safety_violation == True)

    if s.check() == sat:
        violations = []

        s_check = Solver()
        s_check.add(ddi_violation == True, Ibuprofen == ("ibuprofen" in prescribed_list), Naproxen == ("naproxen" in prescribed_list), Warfarin == ("warfarin" in prescribed_list))
        if s_check.check() == sat:
            violations.append("⚠️ [อันตรายรุนแรง] ปฏิกิริยาระหว่างยา (Drug-Drug Interaction): หลีกเลี่ยงการสั่งจ่ายกลุ่มยา NSAIDs ร่วมกับ Warfarin เนื่องจากเพิ่มความเสี่ยงต่อการเกิดภาวะเลือดออกรุนแรงในทางเดินอาหาร")

        s_check = Solver()
        s_check.add(renal_violation == True, Metformin == ("metformin" in prescribed_list), eGFR == val_egfr)
        if s_check.check() == sat:
            violations.append(f"⚠️ [อันตรายรุนแรง] ข้อห้ามใช้ด้านการทำงานของไต: ห้ามสั่งจ่าย Metformin ในผู้ป่วยที่มีภาวะไตเสื่อมรุนแรง (eGFR {raw_egfr} < 30 mL/min/1.73m²)")

        s_check = Solver()
        s_check.add(allergy_violation == True, PenicillinAllergy == ("penicillin" in allergies_list), Amoxicillin == ("amoxicillin" in prescribed_list))
        if s_check.check() == sat:
            violations.append("⚠️ [อันตรายรุนแรง] ประวัติการแพ้ยาร้ายแรง: ผู้ป่วยมีประวัติแพ้ยา Penicillin ห้ามสั่งจ่าย Amoxicillin ซึ่งเป็นอนุพันธ์ในกลุ่มเดียวกัน")

        s_check = Solver()
        s_check.add(cardio_violation == True, Pseudoephedrine == ("pseudoephedrine" in prescribed_list), SystolicBP == val_bp)
        if s_check.check() == sat:
            violations.append(f"⚠️ [อันตรายรุนแรง] ความเสี่ยงระบบหัวใจและหลอดเลือด: ห้ามสั่งจ่ายยา Pseudoephedrine ในผู้ป่วยที่มีภาวะความดันโลหิตสูงรุนแรง (Systolic BP {raw_bp} >= 160 mmHg)")

        return {
            "safe": False,
            "violations": violations
        }
    else:
        return {
            "safe": True,
            "violations": []
        }
