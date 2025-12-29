# -*- coding: utf-8 -*-
"""
HCC Staging & Treatment Recommendation System
Based on BCLC 2022/2025 Guidelines with ALBI/mALBI Score Integration

References:
- Johnson PJ et al. J Clin Oncol 2015;33:550-8
- Chan AWH et al. J Gastroenterol Hepatol 2016;31:1300-6
- Pinato DJ et al. J Hepatol 2017;66:338-46
- Hiraoka A et al. Liver Cancer 2017;6:325-36
- Hiraoka A et al. Liver Cancer 2019;8:121-9
- Kudo M. Liver Cancer 2022;11:99-106
- Reig M et al. J Hepatol 2022;76:681-93
"""

import streamlit as st
import math
from dataclasses import dataclass
from typing import Tuple, Optional

# ============================================================================
# DATA CLASSES & CONSTANTS
# ============================================================================

@dataclass
class PatientData:
    """환자 데이터 클래스"""
    # 간기능 지표
    albumin: float  # g/dL
    bilirubin: float  # mg/dL (내부적으로 mg/dL로 통일)
    inr: float
    ascites: str  # none, mild, moderate_severe
    encephalopathy: str  # none, grade1_2, grade3_4

    # 종양 특성
    tumor_count: int
    max_tumor_size: float  # cm
    portal_vein_invasion: bool
    hepatic_vein_invasion: bool
    extrahepatic_spread: bool

    # 전신 상태
    ecog_ps: int  # 0-4


# BCLC Stage 정의
BCLC_STAGES = {
    "0": {
        "name": "Stage 0 (Very Early)",
        "description": "매우 초기 단계",
        "color": "#28a745",
        "prognosis": "5년 생존율: 80-90%"
    },
    "A": {
        "name": "Stage A (Early)",
        "description": "초기 단계",
        "color": "#17a2b8",
        "prognosis": "5년 생존율: 50-70%"
    },
    "B": {
        "name": "Stage B (Intermediate)",
        "description": "중간 단계",
        "color": "#ffc107",
        "prognosis": "중앙 생존기간: 20개월 이상"
    },
    "C": {
        "name": "Stage C (Advanced)",
        "description": "진행 단계",
        "color": "#fd7e14",
        "prognosis": "중앙 생존기간: 11-13개월"
    },
    "D": {
        "name": "Stage D (Terminal)",
        "description": "말기 단계",
        "color": "#dc3545",
        "prognosis": "중앙 생존기간: 3개월 미만"
    }
}

# mALBI Grade별 예후 정보 (Kudo 2022)
MALBI_PROGNOSIS = {
    "1": {"median_os": "103개월", "resection_os": "N/A", "color": "#28a745"},
    "2a": {"median_os": "71개월", "resection_os": "90개월", "color": "#17a2b8"},
    "2b": {"median_os": "40개월", "resection_os": "62개월", "color": "#ffc107"},
    "3": {"median_os": "N/A", "resection_os": "N/A", "color": "#dc3545"}
}

# 치료 권고안
TREATMENT_RECOMMENDATIONS = {
    "0": {
        "first_line": ["간절제술 (Resection)", "국소소작술 (RFA/MWA)", "간이식 (Transplantation)"],
        "alternative": ["경동맥화학색전술 (TACE) - 수술 불가시"],
        "description": "근치적 치료가 가능한 단계입니다. 간기능과 전신 상태가 양호하면 절제술이나 국소소작술을 우선 고려합니다.",
        "albi_consideration": "ALBI Grade 1: 간절제술 후 간부전(PHLF) 위험 낮음"
    },
    "A": {
        "first_line": ["간절제술 (Resection)", "간이식 (Transplantation)", "국소소작술 (RFA/MWA)"],
        "alternative": ["경동맥화학색전술 (TACE)"],
        "description": "근치적 치료가 가능한 단계입니다. 종양 수와 크기, 간기능에 따라 최적의 치료를 선택합니다.",
        "albi_consideration": "mALBI Grade 2a vs 2b에 따라 수술 적합성 재평가 권고"
    },
    "B": {
        "first_line": ["경동맥화학색전술 (TACE)", "TACE + 전신치료 병용"],
        "alternative": ["간동맥주입화학요법 (HAIC)", "선택적 전신치료"],
        "description": "간동맥을 통한 국소 치료가 표준입니다. 최근에는 전신치료 병용도 고려됩니다.",
        "albi_consideration": "ALBI grade에 따른 TACE 반응 및 생존 예측 가능"
    },
    "C": {
        "first_line": [
            "Atezolizumab + Bevacizumab (IMbrave150)",
            "Durvalumab + Tremelimumab (HIMALAYA)",
            "Sorafenib",
            "Lenvatinib"
        ],
        "alternative": [
            "Regorafenib (2차 치료)",
            "Cabozantinib (2차 치료)",
            "Ramucirumab (AFP ≥400, 2차 치료)",
            "Nivolumab ± Ipilimumab"
        ],
        "description": "전신 항암치료가 표준입니다. 면역관문억제제 기반 병용요법이 1차 치료로 권고됩니다.",
        "albi_consideration": "ALBI grade로 전신 치료 적합성 및 용량 조절 가이드"
    },
    "D": {
        "first_line": ["최선의 지지요법 (Best Supportive Care)"],
        "alternative": ["증상 완화 치료", "호스피스 케어"],
        "description": "적극적인 항암치료보다 삶의 질 향상에 초점을 맞춘 치료가 권고됩니다.",
        "albi_consideration": "ALBI Grade 3: 적극적 치료의 이득 제한적"
    }
}


# ============================================================================
# CALCULATION FUNCTIONS
# ============================================================================

def convert_bilirubin_to_umol(bilirubin_mgdl: float) -> float:
    """mg/dL을 μmol/L로 변환"""
    return bilirubin_mgdl * 17.1


def convert_bilirubin_to_mgdl(bilirubin_umol: float) -> float:
    """μmol/L을 mg/dL로 변환"""
    return bilirubin_umol / 17.1


def convert_albumin_to_gl(albumin_gdl: float) -> float:
    """g/dL을 g/L로 변환"""
    return albumin_gdl * 10


def calculate_albi_score(albumin_gdl: float, bilirubin_mgdl: float) -> Tuple[float, int, str, str]:
    """
    ALBI Score 계산 (Johnson PJ et al. J Clin Oncol 2015)

    공식: ALBI = (log₁₀ bilirubin × 0.66) + (albumin × -0.085)
    - 빌리루빈: μmol/L
    - 알부민: g/L

    Returns:
        Tuple[float, int, str, str]: (ALBI score, ALBI grade, grade description, mALBI grade)
    """
    # 단위 변환
    bilirubin_umol = convert_bilirubin_to_umol(bilirubin_mgdl)
    albumin_gl = convert_albumin_to_gl(albumin_gdl)

    # ALBI score 계산
    albi_score = (math.log10(bilirubin_umol) * 0.66) + (albumin_gl * -0.085)

    # ALBI grade 결정
    if albi_score <= -2.60:
        grade = 1
        description = "Grade 1 (양호한 간기능)"
        malbi_grade = "1"
    elif albi_score <= -2.27:
        grade = 2
        description = "Grade 2 (중등도 간기능 저하)"
        malbi_grade = "2a"
    elif albi_score <= -1.39:
        grade = 2
        description = "Grade 2 (중등도 간기능 저하)"
        malbi_grade = "2b"
    else:
        grade = 3
        description = "Grade 3 (심한 간기능 저하)"
        malbi_grade = "3"

    return round(albi_score, 3), grade, description, malbi_grade


def calculate_child_pugh(albumin: float, bilirubin: float, inr: float,
                         ascites: str, encephalopathy: str) -> Tuple[int, str]:
    """
    Child-Pugh Score 계산

    Returns:
        Tuple[int, str]: (총점, 등급)
    """
    score = 0

    # Bilirubin (mg/dL)
    if bilirubin < 2:
        score += 1
    elif bilirubin <= 3:
        score += 2
    else:
        score += 3

    # Albumin (g/dL)
    if albumin > 3.5:
        score += 1
    elif albumin >= 2.8:
        score += 2
    else:
        score += 3

    # INR
    if inr < 1.7:
        score += 1
    elif inr <= 2.3:
        score += 2
    else:
        score += 3

    # Ascites
    if ascites == "none":
        score += 1
    elif ascites == "mild":
        score += 2
    else:
        score += 3

    # Encephalopathy
    if encephalopathy == "none":
        score += 1
    elif encephalopathy == "grade1_2":
        score += 2
    else:
        score += 3

    # Class 결정
    if score <= 6:
        class_name = "A"
    elif score <= 9:
        class_name = "B"
    else:
        class_name = "C"

    return score, class_name


def determine_bclc_stage(patient: PatientData, child_pugh_class: str, albi_grade: int) -> Tuple[str, bool]:
    """
    BCLC 2022 기준에 따른 병기 결정
    ALBI-based 재분류 포함 (Chan et al. 2016)

    Returns:
        Tuple[str, bool]: (BCLC stage, ALBI에 의한 재분류 여부)
    """
    reclassified = False

    # Terminal Stage (D) - PS 3-4 또는 Child-Pugh C
    if patient.ecog_ps >= 3 or child_pugh_class == "C":
        return "D", False

    # ALBI Grade 3인 경우 Stage D로 재분류 고려 (Chan et al. 2016)
    if albi_grade == 3:
        reclassified = True
        return "D", reclassified

    # Advanced Stage (C) - 혈관 침범 또는 간외전이, PS 1-2
    if (patient.portal_vein_invasion or patient.hepatic_vein_invasion or
        patient.extrahepatic_spread):
        return "C", False

    if patient.ecog_ps in [1, 2]:
        return "C", False

    # 이 시점에서 PS = 0, Child-Pugh A or B, 혈관침범(-), 간외전이(-)

    # Very Early Stage (0) - 단일 종양 ≤2cm
    if (patient.tumor_count == 1 and patient.max_tumor_size <= 2 and
        child_pugh_class == "A"):
        return "0", False

    # Early Stage (A) - Milan criteria 이내
    if patient.tumor_count == 1 and patient.max_tumor_size <= 5:
        return "A", False
    if patient.tumor_count <= 3 and patient.max_tumor_size <= 3:
        return "A", False

    # Intermediate Stage (B) - 그 외 다발성
    return "B", False


def check_milan_criteria(tumor_count: int, max_size: float) -> Tuple[bool, str]:
    """Milan Criteria 충족 여부"""
    if tumor_count == 1 and max_size <= 5:
        return True, "단일 종양 ≤5cm - Milan 기준 충족"
    elif tumor_count <= 3 and max_size <= 3:
        return True, f"종양 {tumor_count}개, 최대 {max_size}cm - Milan 기준 충족"
    else:
        return False, "Milan 기준 미충족"


def check_ucsf_criteria(tumor_count: int, max_size: float) -> Tuple[bool, str]:
    """UCSF Criteria 충족 여부"""
    if tumor_count == 1 and max_size <= 6.5:
        return True, "단일 종양 ≤6.5cm - UCSF 기준 충족"
    elif tumor_count <= 3 and max_size <= 4.5:
        return True, f"종양 {tumor_count}개, 최대 {max_size}cm - UCSF 기준 충족 가능"
    else:
        return False, "UCSF 기준 미충족"


# ============================================================================
# UI COMPONENTS
# ============================================================================

def setup_page():
    """페이지 기본 설정"""
    st.set_page_config(
        page_title="HCC Staging System - ALBI-BCLC",
        page_icon="🏥",
        layout="wide",
        initial_sidebar_state="expanded"
    )

    # Custom CSS
    st.markdown("""
    <style>
        /* 메인 컨테이너 */
        .main-header {
            background: linear-gradient(135deg, #1e3c72 0%, #2a5298 100%);
            padding: 2rem;
            border-radius: 10px;
            margin-bottom: 2rem;
            color: white;
            text-align: center;
        }

        /* 결과 카드 */
        .result-card {
            background: white;
            padding: 1.5rem;
            border-radius: 10px;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
            margin-bottom: 1rem;
            border-left: 5px solid;
        }

        /* 스코어 표시 */
        .score-display {
            font-size: 2.5rem;
            font-weight: bold;
            text-align: center;
            padding: 1rem;
            border-radius: 10px;
            margin: 1rem 0;
        }

        /* mALBI 박스 */
        .malbi-box {
            background: #f8f9fa;
            padding: 1rem;
            border-radius: 8px;
            margin: 0.5rem 0;
            text-align: center;
        }

        /* 치료 권고 */
        .treatment-box {
            background: #f8f9fa;
            padding: 1rem;
            border-radius: 8px;
            margin: 0.5rem 0;
        }

        /* 경고 박스 */
        .warning-box {
            background: #fff3cd;
            border: 1px solid #ffc107;
            padding: 1rem;
            border-radius: 8px;
            margin: 1rem 0;
        }

        /* 정보 박스 */
        .info-box {
            background: #e7f3ff;
            border: 1px solid #0066cc;
            padding: 1rem;
            border-radius: 8px;
            margin: 1rem 0;
        }

        /* 섹션 헤더 */
        .section-header {
            background: #f1f3f4;
            padding: 0.75rem 1rem;
            border-radius: 8px;
            margin: 1.5rem 0 1rem 0;
            font-weight: 600;
            color: #333;
        }

        /* 메트릭 카드 */
        div[data-testid="metric-container"] {
            background: #f8f9fa;
            padding: 1rem;
            border-radius: 8px;
        }

        /* 버튼 스타일 */
        .stButton > button {
            width: 100%;
            background: linear-gradient(135deg, #1e3c72 0%, #2a5298 100%);
            color: white;
            border: none;
            padding: 0.75rem 1.5rem;
            font-size: 1.1rem;
            font-weight: 600;
            border-radius: 8px;
            transition: all 0.3s ease;
        }

        .stButton > button:hover {
            transform: translateY(-2px);
            box-shadow: 0 4px 12px rgba(30, 60, 114, 0.4);
        }

        /* 구분선 */
        hr {
            margin: 2rem 0;
            border: none;
            border-top: 1px solid #e0e0e0;
        }

        /* 재분류 알림 */
        .reclassification-alert {
            background: #fff3cd;
            border: 2px solid #ffc107;
            padding: 1rem;
            border-radius: 8px;
            margin: 1rem 0;
        }
    </style>
    """, unsafe_allow_html=True)


def render_header():
    """헤더 렌더링"""
    st.markdown("""
    <div class="main-header">
        <h1>🏥 HCC Staging & Treatment System</h1>
        <p style="font-size: 1.1rem; opacity: 0.9;">
            BCLC 2022 가이드라인 기반 간세포암 병기 결정 시스템
        </p>
        <p style="font-size: 0.9rem; opacity: 0.8;">
            ALBI / mALBI Grade 통합 평가
        </p>
    </div>
    """, unsafe_allow_html=True)


def render_input_section() -> Optional[PatientData]:
    """입력 섹션 렌더링"""

    with st.sidebar:
        st.markdown("### 📋 환자 정보 입력")
        st.markdown("---")

        # 간기능 검사
        st.markdown("#### 🔬 간기능 검사")

        # Albumin 입력 (직접 입력)
        albumin_input = st.text_input(
            "Albumin (g/dL)",
            value="",
            placeholder="예: 3.5",
            help="정상 범위: 3.5-5.0 g/dL"
        )
        albumin = None
        if albumin_input:
            try:
                albumin = float(albumin_input)
                if albumin < 0.1 or albumin > 10.0:
                    st.error("Albumin 값이 유효 범위를 벗어났습니다 (0.1-10.0)")
                    albumin = None
            except ValueError:
                st.error("유효한 숫자를 입력하세요")
                albumin = None

        # Bilirubin 입력 (단위 선택 가능, 직접 입력)
        bili_col1, bili_col2 = st.columns([3, 2])
        with bili_col1:
            bilirubin_input = st.text_input(
                "Bilirubin",
                value="",
                placeholder="예: 1.0",
                help="정상 범위: 0.1-1.2 mg/dL (1.7-20.5 μmol/L)"
            )
        with bili_col2:
            bilirubin_unit = st.selectbox(
                "단위",
                options=["mg/dL", "μmol/L"],
                index=0,
                label_visibility="collapsed"
            )

        bilirubin_value = None
        bilirubin_mgdl = None
        if bilirubin_input:
            try:
                bilirubin_value = float(bilirubin_input)
                if bilirubin_value < 0.1 or bilirubin_value > 100.0:
                    st.error("Bilirubin 값이 유효 범위를 벗어났습니다")
                    bilirubin_value = None
            except ValueError:
                st.error("유효한 숫자를 입력하세요")
                bilirubin_value = None

        # 단위 변환 (내부적으로 mg/dL 사용)
        if bilirubin_value is not None:
            if bilirubin_unit == "μmol/L":
                bilirubin_mgdl = convert_bilirubin_to_mgdl(bilirubin_value)
                st.caption(f"≈ {bilirubin_mgdl:.2f} mg/dL")
            else:
                bilirubin_mgdl = bilirubin_value
                st.caption(f"≈ {convert_bilirubin_to_umol(bilirubin_value):.1f} μmol/L")

        # INR 입력 (직접 입력)
        inr_input = st.text_input(
            "INR",
            value="",
            placeholder="예: 1.0",
            help="정상 범위: 0.9-1.1"
        )
        inr = None
        if inr_input:
            try:
                inr = float(inr_input)
                if inr < 0.1 or inr > 10.0:
                    st.error("INR 값이 유효 범위를 벗어났습니다 (0.1-10.0)")
                    inr = None
            except ValueError:
                st.error("유효한 숫자를 입력하세요")
                inr = None

        ascites = st.selectbox(
            "복수 (Ascites)",
            options=["none", "mild", "moderate_severe"],
            format_func=lambda x: {"none": "없음", "mild": "경도 (이뇨제 반응)",
                                   "moderate_severe": "중등도-중증"}[x]
        )

        encephalopathy = st.selectbox(
            "간성뇌증 (Encephalopathy)",
            options=["none", "grade1_2", "grade3_4"],
            format_func=lambda x: {"none": "없음", "grade1_2": "Grade 1-2",
                                   "grade3_4": "Grade 3-4"}[x]
        )

        st.markdown("---")

        # 종양 특성
        st.markdown("#### 🔍 종양 특성")

        # 종양 개수 (직접 입력)
        tumor_count_input = st.text_input(
            "종양 개수",
            value="",
            placeholder="예: 1",
            help="종양의 개수를 입력하세요"
        )
        tumor_count = None
        if tumor_count_input:
            try:
                tumor_count = int(tumor_count_input)
                if tumor_count < 1 or tumor_count > 100:
                    st.error("종양 개수가 유효 범위를 벗어났습니다 (1-100)")
                    tumor_count = None
            except ValueError:
                st.error("유효한 정수를 입력하세요")
                tumor_count = None

        # 최대 종양 크기 (직접 입력)
        max_tumor_size_input = st.text_input(
            "최대 종양 크기 (cm)",
            value="",
            placeholder="예: 2.0",
            help="최대 종양의 크기를 cm 단위로 입력하세요"
        )
        max_tumor_size = None
        if max_tumor_size_input:
            try:
                max_tumor_size = float(max_tumor_size_input)
                if max_tumor_size < 0.1 or max_tumor_size > 50.0:
                    st.error("종양 크기가 유효 범위를 벗어났습니다 (0.1-50.0 cm)")
                    max_tumor_size = None
            except ValueError:
                st.error("유효한 숫자를 입력하세요")
                max_tumor_size = None

        st.markdown("##### 혈관 침범")
        col1, col2 = st.columns(2)
        with col1:
            portal_vein = st.checkbox("문맥 침범", value=False)
        with col2:
            hepatic_vein = st.checkbox("간정맥 침범", value=False)

        extrahepatic = st.checkbox("간외 전이", value=False)

        st.markdown("---")

        # 전신 상태
        st.markdown("#### 💪 전신 상태")

        ecog_ps = st.selectbox(
            "ECOG Performance Status",
            options=[0, 1, 2, 3, 4],
            format_func=lambda x: {
                0: "0 - 정상 활동",
                1: "1 - 경미한 증상",
                2: "2 - 낮 시간 50% 미만 누워있음",
                3: "3 - 낮 시간 50% 이상 누워있음",
                4: "4 - 완전히 누워있음"
            }[x]
        )

        st.markdown("---")

        # 계산 버튼
        calculate_btn = st.button("📊 병기 계산", type="primary", use_container_width=True)

        if calculate_btn:
            # 필수 값 확인
            missing_fields = []
            if albumin is None:
                missing_fields.append("Albumin")
            if bilirubin_mgdl is None:
                missing_fields.append("Bilirubin")
            if inr is None:
                missing_fields.append("INR")
            if tumor_count is None:
                missing_fields.append("종양 개수")
            if max_tumor_size is None:
                missing_fields.append("최대 종양 크기")

            if missing_fields:
                st.error(f"다음 항목을 입력해주세요: {', '.join(missing_fields)}")
                return None

            return PatientData(
                albumin=albumin,
                bilirubin=bilirubin_mgdl,
                inr=inr,
                ascites=ascites,
                encephalopathy=encephalopathy,
                tumor_count=tumor_count,
                max_tumor_size=max_tumor_size,
                portal_vein_invasion=portal_vein,
                hepatic_vein_invasion=hepatic_vein,
                extrahepatic_spread=extrahepatic,
                ecog_ps=ecog_ps
            )

    return None


def render_results(patient: PatientData):
    """결과 섹션 렌더링"""

    # 점수 계산
    albi_score, albi_grade, albi_desc, malbi_grade = calculate_albi_score(patient.albumin, patient.bilirubin)
    cp_score, cp_class = calculate_child_pugh(
        patient.albumin, patient.bilirubin, patient.inr,
        patient.ascites, patient.encephalopathy
    )
    bclc_stage, reclassified = determine_bclc_stage(patient, cp_class, albi_grade)
    milan_met, milan_desc = check_milan_criteria(patient.tumor_count, patient.max_tumor_size)
    ucsf_met, ucsf_desc = check_ucsf_criteria(patient.tumor_count, patient.max_tumor_size)

    stage_info = BCLC_STAGES[bclc_stage]
    treatment_info = TREATMENT_RECOMMENDATIONS[bclc_stage]
    malbi_info = MALBI_PROGNOSIS[malbi_grade]

    # 탭 구성
    tab1, tab2, tab3, tab4 = st.tabs(["📊 병기 결과", "🔬 ALBI/mALBI 분석", "💊 치료 권고", "📈 상세 정보"])

    with tab1:
        # ALBI에 의한 재분류 알림
        if reclassified:
            st.markdown("""
            <div class="reclassification-alert">
                <strong>⚠️ ALBI-based 재분류:</strong> ALBI Grade 3으로 인해 Stage D로 재분류되었습니다.
                <br><small>Chan et al. (2016) 연구에서 ALBI-BCLC는 2.2%의 환자를 Stage D로 재분류하였으며,
                이들의 중앙 생존기간은 3개월이었습니다.</small>
            </div>
            """, unsafe_allow_html=True)

        # BCLC Stage 결과
        col1, col2 = st.columns([2, 1])

        with col1:
            st.markdown(f"""
            <div style="background: linear-gradient(135deg, {stage_info['color']}22 0%, {stage_info['color']}11 100%);
                        padding: 2rem; border-radius: 15px; border-left: 6px solid {stage_info['color']};">
                <h2 style="color: {stage_info['color']}; margin-bottom: 0.5rem;">
                    {stage_info['name']}
                </h2>
                <p style="color: #666; font-size: 1.1rem;">{stage_info['description']}</p>
                <p style="color: #888; margin-top: 1rem;">
                    <strong>예후:</strong> {stage_info['prognosis']}
                </p>
            </div>
            """, unsafe_allow_html=True)

        with col2:
            # ALBI/mALBI Score
            albi_color = {1: "#28a745", 2: "#ffc107", 3: "#dc3545"}[albi_grade]
            st.markdown(f"""
            <div style="background: {albi_color}15; padding: 1.5rem; border-radius: 10px;
                        text-align: center; border: 2px solid {albi_color};">
                <p style="color: #666; margin-bottom: 0.25rem;">ALBI Score</p>
                <h2 style="color: {albi_color}; margin: 0;">{albi_score}</h2>
                <p style="color: {albi_color}; font-weight: bold; margin-bottom: 0.5rem;">Grade {albi_grade}</p>
                <hr style="margin: 0.5rem 0; border-color: {albi_color}40;">
                <p style="color: #666; margin-bottom: 0.25rem; font-size: 0.9rem;">mALBI Grade</p>
                <h3 style="color: {malbi_info['color']}; margin: 0;">{malbi_grade}</h3>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        # 간기능 지표
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric("Child-Pugh", f"Class {cp_class}", f"{cp_score}점")
        with col2:
            st.metric("ECOG PS", str(patient.ecog_ps),
                     "양호" if patient.ecog_ps == 0 else "주의 필요")
        with col3:
            st.metric("Milan Criteria", "충족" if milan_met else "미충족")
        with col4:
            st.metric("UCSF Criteria", "충족" if ucsf_met else "미충족")

    with tab2:
        st.markdown("### 🔬 ALBI / mALBI Grade 상세 분석")

        col1, col2 = st.columns(2)

        with col1:
            st.markdown("#### ALBI Grade")
            st.markdown(f"""
            <div style="background: #f8f9fa; padding: 1.5rem; border-radius: 10px;">
                <table style="width: 100%;">
                    <tr style="background: {'#28a74520' if albi_grade == 1 else 'transparent'};">
                        <td style="padding: 0.5rem;"><strong>Grade 1</strong></td>
                        <td>≤ -2.60</td>
                        <td>{'✅ 현재' if albi_grade == 1 else ''}</td>
                    </tr>
                    <tr style="background: {'#ffc10720' if albi_grade == 2 else 'transparent'};">
                        <td style="padding: 0.5rem;"><strong>Grade 2</strong></td>
                        <td>> -2.60 ~ ≤ -1.39</td>
                        <td>{'✅ 현재' if albi_grade == 2 else ''}</td>
                    </tr>
                    <tr style="background: {'#dc354520' if albi_grade == 3 else 'transparent'};">
                        <td style="padding: 0.5rem;"><strong>Grade 3</strong></td>
                        <td>> -1.39</td>
                        <td>{'✅ 현재' if albi_grade == 3 else ''}</td>
                    </tr>
                </table>
            </div>
            """, unsafe_allow_html=True)

        with col2:
            st.markdown("#### mALBI Grade (Modified)")
            st.markdown(f"""
            <div style="background: #f8f9fa; padding: 1.5rem; border-radius: 10px;">
                <table style="width: 100%;">
                    <tr style="background: {'#28a74520' if malbi_grade == '1' else 'transparent'};">
                        <td style="padding: 0.5rem;"><strong>Grade 1</strong></td>
                        <td>≤ -2.60</td>
                        <td>{'✅' if malbi_grade == '1' else ''}</td>
                    </tr>
                    <tr style="background: {'#17a2b820' if malbi_grade == '2a' else 'transparent'};">
                        <td style="padding: 0.5rem;"><strong>Grade 2a</strong></td>
                        <td>> -2.60 ~ ≤ -2.27</td>
                        <td>{'✅' if malbi_grade == '2a' else ''}</td>
                    </tr>
                    <tr style="background: {'#ffc10720' if malbi_grade == '2b' else 'transparent'};">
                        <td style="padding: 0.5rem;"><strong>Grade 2b</strong></td>
                        <td>> -2.27 ~ ≤ -1.39</td>
                        <td>{'✅' if malbi_grade == '2b' else ''}</td>
                    </tr>
                    <tr style="background: {'#dc354520' if malbi_grade == '3' else 'transparent'};">
                        <td style="padding: 0.5rem;"><strong>Grade 3</strong></td>
                        <td>> -1.39</td>
                        <td>{'✅' if malbi_grade == '3' else ''}</td>
                    </tr>
                </table>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("---")

        # mALBI 예후 정보
        st.markdown("#### 📊 mALBI Grade별 예후 (Kudo 2022)")

        col1, col2, col3, col4 = st.columns(4)

        grades = [("1", "Grade 1"), ("2a", "Grade 2a"), ("2b", "Grade 2b"), ("3", "Grade 3")]
        cols = [col1, col2, col3, col4]

        for (grade_key, grade_name), col in zip(grades, cols):
            info = MALBI_PROGNOSIS[grade_key]
            is_current = malbi_grade == grade_key
            with col:
                st.markdown(f"""
                <div style="background: {info['color']}{'30' if is_current else '10'};
                            padding: 1rem; border-radius: 8px; text-align: center;
                            border: {'3px solid ' + info['color'] if is_current else 'none'};">
                    <h4 style="color: {info['color']}; margin-bottom: 0.5rem;">{grade_name}</h4>
                    <p style="font-size: 0.85rem; margin: 0.25rem 0;">
                        <strong>중앙 OS:</strong> {info['median_os']}
                    </p>
                    <p style="font-size: 0.85rem; margin: 0.25rem 0;">
                        <strong>절제 후 OS:</strong> {info['resection_os']}
                    </p>
                    {'<p style="color: ' + info['color'] + '; font-weight: bold;">← 현재</p>' if is_current else ''}
                </div>
                """, unsafe_allow_html=True)

        st.markdown("---")

        # ALBI vs Child-Pugh 비교
        st.markdown("#### 🔄 ALBI vs Child-Pugh 비교")
        st.markdown("""
        | 항목 | Child-Pugh | ALBI/mALBI |
        |------|------------|------------|
        | **변수** | 5개 (알부민, 빌리루빈, INR, 복수, 간성뇌증) | 2개 (알부민, 빌리루빈) |
        | **주관적 변수** | 복수, 간성뇌증 포함 | 없음 (객관적 검사치만) |
        | **재현성** | 검사자 간 변이 있음 | 높은 재현성 |
        | **세분화** | A/B/C 3등급 | mALBI: 1/2a/2b/3 4등급 |
        """)

    with tab3:
        st.markdown("### 🎯 1차 치료 권고")

        for i, treatment in enumerate(treatment_info['first_line'], 1):
            st.markdown(f"""
            <div style="background: #e8f5e9; padding: 1rem; border-radius: 8px;
                        margin: 0.5rem 0; border-left: 4px solid #4caf50;">
                <strong>{i}. {treatment}</strong>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("### 🔄 대안 치료")

        for treatment in treatment_info['alternative']:
            st.markdown(f"""
            <div style="background: #fff3e0; padding: 1rem; border-radius: 8px;
                        margin: 0.5rem 0; border-left: 4px solid #ff9800;">
                • {treatment}
            </div>
            """, unsafe_allow_html=True)

        st.markdown("---")

        st.info(f"💡 **치료 가이드:** {treatment_info['description']}")

        # ALBI 기반 고려사항
        st.markdown(f"""
        <div class="info-box">
            <strong>📌 ALBI 기반 고려사항:</strong><br>
            {treatment_info['albi_consideration']}
        </div>
        """, unsafe_allow_html=True)

        # Stage별 추가 권고
        if bclc_stage in ["0", "A"]:
            if milan_met:
                st.success("✅ Milan 기준 충족 - 간이식 고려 가능")
            if ucsf_met and not milan_met:
                st.warning("⚠️ UCSF 기준 충족 - 확장 기준 간이식 고려 가능")

            # mALBI 기반 수술 적합성
            if malbi_grade in ["1", "2a"]:
                st.success(f"✅ mALBI Grade {malbi_grade}: 간절제술 후 간부전(PHLF) 위험 낮음")
            elif malbi_grade == "2b":
                st.warning("⚠️ mALBI Grade 2b: 간절제술 시 PHLF 위험 중등도 - 신중한 평가 필요")
            else:
                st.error("❌ mALBI Grade 3: 간절제술 부적합")

        if bclc_stage == "C":
            st.markdown("""
            <div class="info-box">
                <strong>📌 면역관문억제제 투여 전 확인사항:</strong>
                <ul>
                    <li>정맥류 출혈 위험 평가 (EGD 권고)</li>
                    <li>자가면역질환 병력 확인</li>
                    <li>B형간염의 경우 항바이러스제 병용</li>
                    <li>ALBI grade에 따른 용량 조절 고려</li>
                </ul>
            </div>
            """, unsafe_allow_html=True)

    with tab4:
        col1, col2 = st.columns(2)

        with col1:
            st.markdown("### 📋 입력된 환자 정보")

            st.markdown("#### 간기능 지표")
            bilirubin_umol = convert_bilirubin_to_umol(patient.bilirubin)
            data_liver = {
                "항목": ["Albumin", "Bilirubin", "INR", "복수", "간성뇌증"],
                "값": [
                    f"{patient.albumin} g/dL ({patient.albumin * 10:.0f} g/L)",
                    f"{patient.bilirubin:.2f} mg/dL ({bilirubin_umol:.1f} μmol/L)",
                    f"{patient.inr}",
                    {"none": "없음", "mild": "경도", "moderate_severe": "중등도-중증"}[patient.ascites],
                    {"none": "없음", "grade1_2": "Grade 1-2", "grade3_4": "Grade 3-4"}[patient.encephalopathy]
                ]
            }
            st.dataframe(data_liver, use_container_width=True, hide_index=True)

            st.markdown("#### 종양 특성")
            data_tumor = {
                "항목": ["종양 개수", "최대 크기", "문맥 침범", "간정맥 침범", "간외 전이"],
                "값": [
                    f"{patient.tumor_count}개",
                    f"{patient.max_tumor_size} cm",
                    "있음" if patient.portal_vein_invasion else "없음",
                    "있음" if patient.hepatic_vein_invasion else "없음",
                    "있음" if patient.extrahepatic_spread else "없음"
                ]
            }
            st.dataframe(data_tumor, use_container_width=True, hide_index=True)

        with col2:
            st.markdown("### 📊 ALBI Score 계산 과정")

            bilirubin_umol = convert_bilirubin_to_umol(patient.bilirubin)
            albumin_gl = convert_albumin_to_gl(patient.albumin)
            st.code(f"""
ALBI = (log₁₀ bilirubin × 0.66) + (albumin × -0.085)

[단위 변환]
Bilirubin: {patient.bilirubin:.2f} mg/dL × 17.1 = {bilirubin_umol:.1f} μmol/L
Albumin: {patient.albumin} g/dL × 10 = {albumin_gl:.0f} g/L

[계산]
ALBI = (log₁₀({bilirubin_umol:.1f}) × 0.66) + ({albumin_gl:.0f} × -0.085)
     = ({math.log10(bilirubin_umol):.4f} × 0.66) + ({albumin_gl * -0.085:.4f})
     = {math.log10(bilirubin_umol) * 0.66:.4f} + {albumin_gl * -0.085:.4f}
     = {albi_score}

[결과]
→ ALBI Grade {albi_grade}
→ mALBI Grade {malbi_grade}
            """)

            # Child-Pugh Score 상세
            st.markdown("#### Child-Pugh Score 상세")

            cp_bili = 1 if patient.bilirubin < 2 else (2 if patient.bilirubin <= 3 else 3)
            cp_alb = 1 if patient.albumin > 3.5 else (2 if patient.albumin >= 2.8 else 3)
            cp_inr = 1 if patient.inr < 1.7 else (2 if patient.inr <= 2.3 else 3)
            cp_asc = 1 if patient.ascites == "none" else (2 if patient.ascites == "mild" else 3)
            cp_enc = 1 if patient.encephalopathy == "none" else (2 if patient.encephalopathy == "grade1_2" else 3)

            st.markdown(f"""
            | 항목 | 값 | 점수 |
            |------|-----|------|
            | Bilirubin | {patient.bilirubin:.2f} mg/dL | {cp_bili}점 |
            | Albumin | {patient.albumin} g/dL | {cp_alb}점 |
            | INR | {patient.inr} | {cp_inr}점 |
            | 복수 | {"없음" if patient.ascites == "none" else ("경도" if patient.ascites == "mild" else "중등도-중증")} | {cp_asc}점 |
            | 간성뇌증 | {"없음" if patient.encephalopathy == "none" else ("1-2" if patient.encephalopathy == "grade1_2" else "3-4")} | {cp_enc}점 |
            | **총점** | | **{cp_score}점 (Class {cp_class})** |
            """)


def render_reference():
    """참고 정보 렌더링"""
    with st.expander("📚 ALBI-BCLC 가이드라인 및 주요 연구"):
        st.markdown("""
        ### ALBI Score (Johnson et al. 2015)

        ```
        ALBI = (log₁₀ bilirubin × 0.66) + (albumin × -0.085)
        ```
        - 빌리루빈: μmol/L
        - 알부민: g/L

        ---

        ### ALBI Grade 분류

        | Grade | ALBI Score | 간기능 |
        |-------|------------|--------|
        | Grade 1 | ≤ -2.60 | 양호 |
        | Grade 2 | > -2.60 ~ ≤ -1.39 | 중등도 저하 |
        | Grade 3 | > -1.39 | 심한 저하 |

        ---

        ### Modified ALBI (mALBI) Grade (Hiraoka et al. 2017)

        | mALBI Grade | ALBI Score | 중앙 OS |
        |-------------|------------|---------|
        | Grade 1 | ≤ -2.60 | 103개월 |
        | Grade 2a | > -2.60 ~ ≤ -2.27 | 71개월 |
        | Grade 2b | > -2.27 ~ ≤ -1.39 | 40개월 |
        | Grade 3 | > -1.39 | - |

        ---

        ### BCLC Staging System (2022 Update)

        | Stage | PS | 간기능 | 종양 특성 | 치료 |
        |-------|-----|--------|-----------|------|
        | **0** (Very Early) | 0 | CP-A / ALBI 1 | 단일 ≤2cm | 절제/소작/이식 |
        | **A** (Early) | 0 | CP-A,B / ALBI 1-2 | 단일 또는 ≤3개(각≤3cm) | 절제/소작/이식 |
        | **B** (Intermediate) | 0 | CP-A,B / ALBI 1-2 | 다발성, 혈관침범(-) | TACE |
        | **C** (Advanced) | 1-2 | CP-A,B / ALBI 1-2 | 혈관침범/간외전이 | 전신치료 |
        | **D** (Terminal) | 3-4 | CP-C / ALBI 3 | Any | BSC |

        ---

        ### 주요 연구 비교표

        | 연구 | 대상 | 주요 결과 |
        |------|------|----------|
        | Chan et al. 2016 | 3,696명 | ALBI-BCLC와 CP-BCLC 예후 예측력 동등; 2.2% Stage D 재분류 |
        | Pinato et al. 2017 | 다기관 국제 코호트 | 모든 BCLC 병기에서 ALBI grade 검증 완료 |
        | Hiraoka et al. 2017 | 46,681명 (일본) | mALBI-T score가 JIS보다 우수한 예후 예측력 |
        | Hiraoka et al. 2019 | 6,649명 | mALBI-T의 c-index 0.755 vs JIS 0.739 |
        | Kudo 2022 | 85,636명 | mALBI grade 1의 중앙 OS 103개월 vs CP-A 80개월 |

        ---

        ### 주요 참고문헌

        1. Johnson PJ et al. Assessment of liver function in patients with HCC: the ALBI grade. **J Clin Oncol** 2015;33:550-8
        2. Chan AWH et al. Integration of ALBI score into BCLC system for HCC. **J Gastroenterol Hepatol** 2016;31:1300-6
        3. Pinato DJ et al. The ALBI grade provides objective hepatic reserve estimation across each BCLC stage. **J Hepatol** 2017;66:338-46
        4. Hiraoka A et al. Validation of ALBI grade in a nationwide survey of 46,681 HCC patients. **Liver Cancer** 2017;6:325-36
        5. Hiraoka A et al. Validation of mALBI grade for more detailed assessment. **Liver Cancer** 2019;8:121-9
        6. Kudo M. Modified ALBI grade shows better prognostic value for HCC. **Liver Cancer** 2022;11:99-106
        7. Reig M et al. BCLC strategy: The 2022 update. **J Hepatol** 2022;76:681-93
        """)


def render_disclaimer():
    """면책조항 렌더링"""
    st.markdown("---")
    st.markdown("""
    <div style="background: #f8f9fa; padding: 1rem; border-radius: 8px; font-size: 0.85rem; color: #666;">
        <strong>⚠️ 면책조항:</strong> 이 도구는 임상 의사결정을 보조하기 위한 참고용입니다.
        최종 치료 결정은 환자의 전반적인 상태, 선호도, 기관의 전문성 등을 종합적으로 고려하여
        담당 의료진이 내려야 합니다. 개별 환자에 대한 의료적 조언을 대체하지 않습니다.
        <br><br>
        <strong>📖 근거:</strong> ALBI/mALBI 점수 체계는 peer-reviewed 논문에 기반하며,
        BCLC 2022 가이드라인을 준수합니다.
    </div>
    """, unsafe_allow_html=True)


# ============================================================================
# MAIN APPLICATION
# ============================================================================

def main():
    """메인 애플리케이션"""
    setup_page()
    render_header()

    # 입력 섹션
    patient_data = render_input_section()

    # 메인 컨텐츠 영역
    if patient_data:
        render_results(patient_data)
    else:
        # 초기 화면
        st.markdown("""
        <div style="text-align: center; padding: 3rem; background: #f8f9fa; border-radius: 15px;">
            <h3 style="color: #666;">👈 좌측 사이드바에서 환자 정보를 입력하세요</h3>
            <p style="color: #888;">
                간기능 검사, 종양 특성, 전신 상태를 입력하면<br>
                ALBI/mALBI Grade와 BCLC 2022 병기를 확인할 수 있습니다.
            </p>
        </div>
        """, unsafe_allow_html=True)

        # 빠른 참조 정보
        col1, col2, col3 = st.columns(3)

        with col1:
            st.markdown("""
            <div style="background: #e3f2fd; padding: 1.5rem; border-radius: 10px; height: 220px;">
                <h4 style="color: #1565c0;">📊 ALBI Score</h4>
                <p style="font-size: 0.9rem;">
                    Albumin-Bilirubin score는 객관적 검사치만으로
                    간기능을 평가합니다. Child-Pugh의 주관적 변수
                    (복수, 간성뇌증)를 배제하여 재현성이 높습니다.
                </p>
            </div>
            """, unsafe_allow_html=True)

        with col2:
            st.markdown("""
            <div style="background: #e8f5e9; padding: 1.5rem; border-radius: 10px; height: 220px;">
                <h4 style="color: #2e7d32;">🔬 mALBI Grade</h4>
                <p style="font-size: 0.9rem;">
                    Modified ALBI는 Grade 2를 2a/2b로 세분화하여
                    더 정밀한 예후 층화를 제공합니다.
                    일본 85,636명 연구에서 검증되었습니다.
                </p>
            </div>
            """, unsafe_allow_html=True)

        with col3:
            st.markdown("""
            <div style="background: #fff3e0; padding: 1.5rem; border-radius: 10px; height: 220px;">
                <h4 style="color: #ef6c00;">🎯 BCLC 2022</h4>
                <p style="font-size: 0.9rem;">
                    Barcelona Clinic Liver Cancer 병기 시스템은
                    간세포암의 표준 병기 체계입니다.
                    ALBI 통합으로 더 정밀한 환자 선별이 가능합니다.
                </p>
            </div>
            """, unsafe_allow_html=True)

    render_reference()
    render_disclaimer()


if __name__ == "__main__":
    main()
