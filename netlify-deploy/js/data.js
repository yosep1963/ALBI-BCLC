/**
 * HCC Staging System - Data Constants
 * BCLC 2022 Guidelines with ALBI/mALBI Score Integration
 */

const BCLC_STAGES = {
    "0": {
        name: "Stage 0 (Very Early)",
        description: "매우 초기 단계",
        color: "#28a745",
        prognosis: "5년 생존율: 80-90%"
    },
    "A": {
        name: "Stage A (Early)",
        description: "초기 단계",
        color: "#17a2b8",
        prognosis: "5년 생존율: 50-70%"
    },
    "B": {
        name: "Stage B (Intermediate)",
        description: "중간 단계",
        color: "#ffc107",
        prognosis: "중앙 생존기간: 20개월 이상"
    },
    "C": {
        name: "Stage C (Advanced)",
        description: "진행 단계",
        color: "#fd7e14",
        prognosis: "중앙 생존기간: 11-13개월"
    },
    "D": {
        name: "Stage D (Terminal)",
        description: "말기 단계",
        color: "#dc3545",
        prognosis: "중앙 생존기간: 3개월 미만"
    }
};

const MALBI_PROGNOSIS = {
    "1": { medianOS: "103개월", resectionOS: "N/A", color: "#28a745" },
    "2a": { medianOS: "71개월", resectionOS: "90개월", color: "#17a2b8" },
    "2b": { medianOS: "40개월", resectionOS: "62개월", color: "#ffc107" },
    "3": { medianOS: "N/A", resectionOS: "N/A", color: "#dc3545" }
};

const TREATMENT_RECOMMENDATIONS = {
    "0": {
        firstLine: ["간절제술 (Resection)", "국소소작술 (RFA/MWA)", "간이식 (Transplantation)"],
        alternative: ["경동맥화학색전술 (TACE) - 수술 불가시"],
        description: "근치적 치료가 가능한 단계입니다. 간기능과 전신 상태가 양호하면 절제술이나 국소소작술을 우선 고려합니다.",
        albiConsideration: "ALBI Grade 1: 간절제술 후 간부전(PHLF) 위험 낮음"
    },
    "A": {
        firstLine: ["간절제술 (Resection)", "간이식 (Transplantation)", "국소소작술 (RFA/MWA)"],
        alternative: ["경동맥화학색전술 (TACE)"],
        description: "근치적 치료가 가능한 단계입니다. 종양 수와 크기, 간기능에 따라 최적의 치료를 선택합니다.",
        albiConsideration: "mALBI Grade 2a vs 2b에 따라 수술 적합성 재평가 권고"
    },
    "B": {
        firstLine: ["경동맥화학색전술 (TACE)", "TACE + 전신치료 병용"],
        alternative: ["간동맥주입화학요법 (HAIC)", "선택적 전신치료"],
        description: "간동맥을 통한 국소 치료가 표준입니다. 최근에는 전신치료 병용도 고려됩니다.",
        albiConsideration: "ALBI grade에 따른 TACE 반응 및 생존 예측 가능"
    },
    "C": {
        firstLine: [
            "Atezolizumab + Bevacizumab (IMbrave150)",
            "Durvalumab + Tremelimumab (HIMALAYA)",
            "Sorafenib",
            "Lenvatinib"
        ],
        alternative: [
            "Regorafenib (2차 치료)",
            "Cabozantinib (2차 치료)",
            "Ramucirumab (AFP ≥400, 2차 치료)",
            "Nivolumab ± Ipilimumab"
        ],
        description: "전신 항암치료가 표준입니다. 면역관문억제제 기반 병용요법이 1차 치료로 권고됩니다.",
        albiConsideration: "ALBI grade로 전신 치료 적합성 및 용량 조절 가이드"
    },
    "D": {
        firstLine: ["최선의 지지요법 (Best Supportive Care)"],
        alternative: ["증상 완화 치료", "호스피스 케어"],
        description: "적극적인 항암치료보다 삶의 질 향상에 초점을 맞춘 치료가 권고됩니다.",
        albiConsideration: "ALBI Grade 3: 적극적 치료의 이득 제한적"
    }
};

const ASCITES_LABELS = {
    none: "없음",
    mild: "경도",
    moderate_severe: "중등도-중증"
};

const ENCEPHALOPATHY_LABELS = {
    none: "없음",
    grade1_2: "Grade 1-2",
    grade3_4: "Grade 3-4"
};
