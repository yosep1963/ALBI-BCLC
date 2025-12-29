/**
 * HCC Staging System - Calculator Functions
 * Based on BCLC 2022 Guidelines with ALBI/mALBI Score Integration
 */

/**
 * Unit Conversions
 */
function convertBilirubinToUmol(bilirubinMgdl) {
    return bilirubinMgdl * 17.1;
}

function convertBilirubinToMgdl(bilirubinUmol) {
    return bilirubinUmol / 17.1;
}

function convertAlbuminToGL(albuminGdl) {
    return albuminGdl * 10;
}

/**
 * Calculate ALBI Score (Johnson PJ et al. J Clin Oncol 2015)
 * Formula: ALBI = (log10 bilirubin x 0.66) + (albumin x -0.085)
 * - Bilirubin: μmol/L
 * - Albumin: g/L
 */
function calculateALBIScore(albuminGdl, bilirubinMgdl) {
    const bilirubinUmol = convertBilirubinToUmol(bilirubinMgdl);
    const albuminGL = convertAlbuminToGL(albuminGdl);

    const albiScore = (Math.log10(bilirubinUmol) * 0.66) + (albuminGL * -0.085);

    let grade, description, malbiGrade;

    if (albiScore <= -2.60) {
        grade = 1;
        description = "Grade 1 (양호한 간기능)";
        malbiGrade = "1";
    } else if (albiScore <= -2.27) {
        grade = 2;
        description = "Grade 2 (중등도 간기능 저하)";
        malbiGrade = "2a";
    } else if (albiScore <= -1.39) {
        grade = 2;
        description = "Grade 2 (중등도 간기능 저하)";
        malbiGrade = "2b";
    } else {
        grade = 3;
        description = "Grade 3 (심한 간기능 저하)";
        malbiGrade = "3";
    }

    return {
        score: parseFloat(albiScore.toFixed(3)),
        grade,
        description,
        malbiGrade,
        bilirubinUmol,
        albuminGL
    };
}

/**
 * Calculate Child-Pugh Score
 */
function calculateChildPugh(albumin, bilirubin, inr, ascites, encephalopathy) {
    let score = 0;

    // Bilirubin (mg/dL)
    if (bilirubin < 2) score += 1;
    else if (bilirubin <= 3) score += 2;
    else score += 3;

    // Albumin (g/dL)
    if (albumin > 3.5) score += 1;
    else if (albumin >= 2.8) score += 2;
    else score += 3;

    // INR
    if (inr < 1.7) score += 1;
    else if (inr <= 2.3) score += 2;
    else score += 3;

    // Ascites
    if (ascites === "none") score += 1;
    else if (ascites === "mild") score += 2;
    else score += 3;

    // Encephalopathy
    if (encephalopathy === "none") score += 1;
    else if (encephalopathy === "grade1_2") score += 2;
    else score += 3;

    // Class determination
    let className;
    if (score <= 6) className = "A";
    else if (score <= 9) className = "B";
    else className = "C";

    // Individual scores for detail view
    const details = {
        bilirubin: bilirubin < 2 ? 1 : (bilirubin <= 3 ? 2 : 3),
        albumin: albumin > 3.5 ? 1 : (albumin >= 2.8 ? 2 : 3),
        inr: inr < 1.7 ? 1 : (inr <= 2.3 ? 2 : 3),
        ascites: ascites === "none" ? 1 : (ascites === "mild" ? 2 : 3),
        encephalopathy: encephalopathy === "none" ? 1 : (encephalopathy === "grade1_2" ? 2 : 3)
    };

    return { score, className, details };
}

/**
 * Determine BCLC Stage (2022 Guidelines)
 */
function determineBCLCStage(patient, childPughClass, albiGrade) {
    let reclassified = false;

    // Terminal Stage (D) - PS 3-4 or Child-Pugh C
    if (patient.ecogPS >= 3 || childPughClass === "C") {
        return { stage: "D", reclassified: false };
    }

    // ALBI Grade 3 -> Stage D reclassification (Chan et al. 2016)
    if (albiGrade === 3) {
        return { stage: "D", reclassified: true };
    }

    // Advanced Stage (C) - Vascular invasion or extrahepatic spread, PS 1-2
    if (patient.portalVeinInvasion || patient.hepaticVeinInvasion || patient.extrahepaticSpread) {
        return { stage: "C", reclassified: false };
    }

    if (patient.ecogPS === 1 || patient.ecogPS === 2) {
        return { stage: "C", reclassified: false };
    }

    // At this point: PS = 0, Child-Pugh A or B, no vascular invasion, no extrahepatic spread

    // Very Early Stage (0) - Single tumor ≤2cm
    if (patient.tumorCount === 1 && patient.maxTumorSize <= 2 && childPughClass === "A") {
        return { stage: "0", reclassified: false };
    }

    // Early Stage (A) - Within Milan criteria
    if (patient.tumorCount === 1 && patient.maxTumorSize <= 5) {
        return { stage: "A", reclassified: false };
    }
    if (patient.tumorCount <= 3 && patient.maxTumorSize <= 3) {
        return { stage: "A", reclassified: false };
    }

    // Intermediate Stage (B) - Other multinodular
    return { stage: "B", reclassified: false };
}

/**
 * Check Milan Criteria
 */
function checkMilanCriteria(tumorCount, maxSize) {
    if (tumorCount === 1 && maxSize <= 5) {
        return { met: true, description: "단일 종양 ≤5cm - Milan 기준 충족" };
    } else if (tumorCount <= 3 && maxSize <= 3) {
        return { met: true, description: `종양 ${tumorCount}개, 최대 ${maxSize}cm - Milan 기준 충족` };
    } else {
        return { met: false, description: "Milan 기준 미충족" };
    }
}

/**
 * Check UCSF Criteria
 */
function checkUCSFCriteria(tumorCount, maxSize) {
    if (tumorCount === 1 && maxSize <= 6.5) {
        return { met: true, description: "단일 종양 ≤6.5cm - UCSF 기준 충족" };
    } else if (tumorCount <= 3 && maxSize <= 4.5) {
        return { met: true, description: `종양 ${tumorCount}개, 최대 ${maxSize}cm - UCSF 기준 충족 가능` };
    } else {
        return { met: false, description: "UCSF 기준 미충족" };
    }
}

/**
 * Calculate all results
 */
function calculateResults(patient) {
    const albi = calculateALBIScore(patient.albumin, patient.bilirubin);
    const childPugh = calculateChildPugh(
        patient.albumin,
        patient.bilirubin,
        patient.inr,
        patient.ascites,
        patient.encephalopathy
    );
    const bclc = determineBCLCStage(patient, childPugh.className, albi.grade);
    const milan = checkMilanCriteria(patient.tumorCount, patient.maxTumorSize);
    const ucsf = checkUCSFCriteria(patient.tumorCount, patient.maxTumorSize);

    return {
        albi,
        childPugh,
        bclc,
        milan,
        ucsf,
        stageInfo: BCLC_STAGES[bclc.stage],
        treatmentInfo: TREATMENT_RECOMMENDATIONS[bclc.stage],
        malbiInfo: MALBI_PROGNOSIS[albi.malbiGrade]
    };
}
