/**
 * HCC Staging System - Application Logic
 */

document.addEventListener('DOMContentLoaded', () => {
    initializeApp();
});

function initializeApp() {
    // Event listeners
    document.getElementById('calculate-btn').addEventListener('click', handleCalculate);
    document.getElementById('bilirubin').addEventListener('input', updateBilirubinConversion);
    document.getElementById('bilirubin-unit').addEventListener('change', updateBilirubinConversion);

    // Tab functionality
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.addEventListener('click', handleTabClick);
    });

    // Input validation on blur
    const inputs = document.querySelectorAll('input[type="number"]');
    inputs.forEach(input => {
        input.addEventListener('blur', validateInput);
    });
}

function validateInput(e) {
    const input = e.target;
    const value = parseFloat(input.value);
    const min = parseFloat(input.min);
    const max = parseFloat(input.max);

    if (input.value && (isNaN(value) || value < min || value > max)) {
        input.classList.add('invalid');
    } else {
        input.classList.remove('invalid');
    }
}

function updateBilirubinConversion() {
    const value = parseFloat(document.getElementById('bilirubin').value);
    const unit = document.getElementById('bilirubin-unit').value;
    const hint = document.getElementById('bilirubin-conversion');

    if (!isNaN(value) && value > 0) {
        if (unit === 'umol') {
            const mgdl = convertBilirubinToMgdl(value);
            hint.textContent = `≈ ${mgdl.toFixed(2)} mg/dL`;
        } else {
            const umol = convertBilirubinToUmol(value);
            hint.textContent = `≈ ${umol.toFixed(1)} μmol/L`;
        }
    } else {
        hint.textContent = '정상: 0.1-1.2 mg/dL';
    }
}

function handleCalculate() {
    const errorEl = document.getElementById('error-message');
    errorEl.classList.add('hidden');

    // Collect input values
    const albumin = parseFloat(document.getElementById('albumin').value);
    const bilirubinValue = parseFloat(document.getElementById('bilirubin').value);
    const bilirubinUnit = document.getElementById('bilirubin-unit').value;
    const inr = parseFloat(document.getElementById('inr').value);
    const ascites = document.getElementById('ascites').value;
    const encephalopathy = document.getElementById('encephalopathy').value;
    const tumorCount = parseInt(document.getElementById('tumor-count').value);
    const tumorSize = parseFloat(document.getElementById('tumor-size').value);
    const portalVein = document.getElementById('portal-vein').checked;
    const hepaticVein = document.getElementById('hepatic-vein').checked;
    const extrahepatic = document.getElementById('extrahepatic').checked;
    const ecogPS = parseInt(document.getElementById('ecog-ps').value);

    // Validation
    const missingFields = [];
    if (isNaN(albumin)) missingFields.push('Albumin');
    if (isNaN(bilirubinValue)) missingFields.push('Bilirubin');
    if (isNaN(inr)) missingFields.push('INR');
    if (isNaN(tumorCount)) missingFields.push('종양 개수');
    if (isNaN(tumorSize)) missingFields.push('최대 종양 크기');

    if (missingFields.length > 0) {
        errorEl.textContent = `다음 항목을 입력해주세요: ${missingFields.join(', ')}`;
        errorEl.classList.remove('hidden');
        return;
    }

    // Convert bilirubin if needed
    const bilirubin = bilirubinUnit === 'umol' ? convertBilirubinToMgdl(bilirubinValue) : bilirubinValue;

    // Create patient object
    const patient = {
        albumin,
        bilirubin,
        bilirubinOriginal: bilirubinValue,
        bilirubinUnit,
        inr,
        ascites,
        encephalopathy,
        tumorCount,
        maxTumorSize: tumorSize,
        portalVeinInvasion: portalVein,
        hepaticVeinInvasion: hepaticVein,
        extrahepaticSpread: extrahepatic,
        ecogPS
    };

    // Calculate and display results
    const results = calculateResults(patient);
    displayResults(patient, results);
}

function displayResults(patient, results) {
    const resultsSection = document.getElementById('results-section');
    resultsSection.classList.remove('hidden');

    // Scroll to results
    resultsSection.scrollIntoView({ behavior: 'smooth', block: 'start' });

    // BCLC Stage
    const stageInfo = results.stageInfo;
    const bclcCard = document.getElementById('bclc-result');
    bclcCard.style.borderColor = stageInfo.color;
    bclcCard.style.backgroundColor = stageInfo.color + '15';

    document.getElementById('bclc-stage-name').textContent = stageInfo.name;
    document.getElementById('bclc-stage-name').style.color = stageInfo.color;
    document.getElementById('bclc-description').textContent = stageInfo.description;
    document.getElementById('bclc-prognosis').textContent = `예후: ${stageInfo.prognosis}`;

    // ALBI Score
    const albiColor = { 1: '#28a745', 2: '#ffc107', 3: '#dc3545' }[results.albi.grade];
    const albiCard = document.querySelector('.albi-card');
    albiCard.style.borderColor = albiColor;
    albiCard.style.backgroundColor = albiColor + '15';

    document.getElementById('albi-score').textContent = results.albi.score;
    document.getElementById('albi-score').style.color = albiColor;
    document.getElementById('albi-grade').textContent = `Grade ${results.albi.grade}`;
    document.getElementById('albi-grade').style.color = albiColor;

    // mALBI Grade
    const malbiCard = document.querySelector('.malbi-card');
    const malbiColor = results.malbiInfo.color;
    malbiCard.style.borderColor = malbiColor;
    malbiCard.style.backgroundColor = malbiColor + '15';
    document.getElementById('malbi-grade').textContent = results.albi.malbiGrade;
    document.getElementById('malbi-grade').style.color = malbiColor;

    // Metrics
    document.getElementById('cp-class').textContent = `Class ${results.childPugh.className}`;
    document.getElementById('cp-score').textContent = `${results.childPugh.score}점`;
    document.getElementById('ecog-result').textContent = patient.ecogPS;
    document.getElementById('milan-result').textContent = results.milan.met ? '충족' : '미충족';
    document.getElementById('milan-result').style.color = results.milan.met ? '#28a745' : '#dc3545';
    document.getElementById('ucsf-result').textContent = results.ucsf.met ? '충족' : '미충족';
    document.getElementById('ucsf-result').style.color = results.ucsf.met ? '#28a745' : '#dc3545';

    // Reclassification alert
    const reclassAlert = document.getElementById('reclassification-alert');
    if (results.bclc.reclassified) {
        reclassAlert.classList.remove('hidden');
    } else {
        reclassAlert.classList.add('hidden');
    }

    // Treatment tab
    renderTreatmentTab(results, patient);

    // ALBI detail tab
    renderALBIDetailTab(results);

    // Detail tab
    renderDetailTab(patient, results);
}

function renderTreatmentTab(results, patient) {
    const treatmentInfo = results.treatmentInfo;

    // First line treatments
    const firstLineEl = document.getElementById('first-line-treatments');
    firstLineEl.innerHTML = treatmentInfo.firstLine
        .map((t, i) => `<div class="treatment-item first-line">${i + 1}. ${t}</div>`)
        .join('');

    // Alternative treatments
    const altEl = document.getElementById('alternative-treatments');
    altEl.innerHTML = treatmentInfo.alternative
        .map(t => `<div class="treatment-item alternative">• ${t}</div>`)
        .join('');

    // Description
    document.getElementById('treatment-description').innerHTML = `<strong>치료 가이드:</strong> ${treatmentInfo.description}`;

    // ALBI consideration
    document.getElementById('albi-consideration').innerHTML = `<strong>ALBI 기반 고려사항:</strong> ${treatmentInfo.albiConsideration}`;

    // Additional notes
    const notesEl = document.getElementById('additional-notes');
    notesEl.innerHTML = '';

    const stage = results.bclc.stage;
    const malbiGrade = results.albi.malbiGrade;

    if (stage === '0' || stage === 'A') {
        if (results.milan.met) {
            notesEl.innerHTML += `<div class="alert success">Milan 기준 충족 - 간이식 고려 가능</div>`;
        }
        if (results.ucsf.met && !results.milan.met) {
            notesEl.innerHTML += `<div class="alert warning">UCSF 기준 충족 - 확장 기준 간이식 고려 가능</div>`;
        }

        if (malbiGrade === '1' || malbiGrade === '2a') {
            notesEl.innerHTML += `<div class="alert success">mALBI Grade ${malbiGrade}: 간절제술 후 간부전(PHLF) 위험 낮음</div>`;
        } else if (malbiGrade === '2b') {
            notesEl.innerHTML += `<div class="alert warning">mALBI Grade 2b: 간절제술 시 PHLF 위험 중등도 - 신중한 평가 필요</div>`;
        } else {
            notesEl.innerHTML += `<div class="alert error">mALBI Grade 3: 간절제술 부적합</div>`;
        }
    }

    if (stage === 'C') {
        notesEl.innerHTML += `
            <div class="info-box">
                <strong>면역관문억제제 투여 전 확인사항:</strong>
                <ul style="margin: 0.5rem 0 0 1rem; font-size: 0.875rem;">
                    <li>정맥류 출혈 위험 평가 (EGD 권고)</li>
                    <li>자가면역질환 병력 확인</li>
                    <li>B형간염의 경우 항바이러스제 병용</li>
                    <li>ALBI grade에 따른 용량 조절 고려</li>
                </ul>
            </div>
        `;
    }
}

function renderALBIDetailTab(results) {
    const albiGrade = results.albi.grade;
    const malbiGrade = results.albi.malbiGrade;

    // ALBI Grade Table
    const albiTableEl = document.getElementById('albi-grade-table');
    albiTableEl.innerHTML = `
        <div class="grade-row ${albiGrade === 1 ? 'current bg-success' : ''}" style="${albiGrade === 1 ? 'background: #28a74520' : ''}">
            <span><strong>Grade 1</strong></span>
            <span>≤ -2.60</span>
            <span>${albiGrade === 1 ? '← 현재' : ''}</span>
        </div>
        <div class="grade-row ${albiGrade === 2 ? 'current bg-warning' : ''}" style="${albiGrade === 2 ? 'background: #ffc10720' : ''}">
            <span><strong>Grade 2</strong></span>
            <span>> -2.60 ~ ≤ -1.39</span>
            <span>${albiGrade === 2 ? '← 현재' : ''}</span>
        </div>
        <div class="grade-row ${albiGrade === 3 ? 'current bg-danger' : ''}" style="${albiGrade === 3 ? 'background: #dc354520' : ''}">
            <span><strong>Grade 3</strong></span>
            <span>> -1.39</span>
            <span>${albiGrade === 3 ? '← 현재' : ''}</span>
        </div>
    `;

    // mALBI Grade Table
    const malbiTableEl = document.getElementById('malbi-grade-table');
    malbiTableEl.innerHTML = `
        <div class="grade-row ${malbiGrade === '1' ? 'current' : ''}" style="${malbiGrade === '1' ? 'background: #28a74520' : ''}">
            <span><strong>Grade 1</strong></span>
            <span>≤ -2.60</span>
            <span>${malbiGrade === '1' ? '← 현재' : ''}</span>
        </div>
        <div class="grade-row ${malbiGrade === '2a' ? 'current' : ''}" style="${malbiGrade === '2a' ? 'background: #17a2b820' : ''}">
            <span><strong>Grade 2a</strong></span>
            <span>> -2.60 ~ ≤ -2.27</span>
            <span>${malbiGrade === '2a' ? '← 현재' : ''}</span>
        </div>
        <div class="grade-row ${malbiGrade === '2b' ? 'current' : ''}" style="${malbiGrade === '2b' ? 'background: #ffc10720' : ''}">
            <span><strong>Grade 2b</strong></span>
            <span>> -2.27 ~ ≤ -1.39</span>
            <span>${malbiGrade === '2b' ? '← 현재' : ''}</span>
        </div>
        <div class="grade-row ${malbiGrade === '3' ? 'current' : ''}" style="${malbiGrade === '3' ? 'background: #dc354520' : ''}">
            <span><strong>Grade 3</strong></span>
            <span>> -1.39</span>
            <span>${malbiGrade === '3' ? '← 현재' : ''}</span>
        </div>
    `;

    // mALBI Prognosis Cards
    const prognosisEl = document.getElementById('malbi-prognosis-cards');
    const grades = [
        { key: '1', name: 'Grade 1' },
        { key: '2a', name: 'Grade 2a' },
        { key: '2b', name: 'Grade 2b' },
        { key: '3', name: 'Grade 3' }
    ];

    prognosisEl.innerHTML = grades.map(g => {
        const info = MALBI_PROGNOSIS[g.key];
        const isCurrent = malbiGrade === g.key;
        return `
            <div class="prognosis-card ${isCurrent ? 'current' : ''}"
                 style="background: ${info.color}${isCurrent ? '30' : '15'};
                        ${isCurrent ? `border-color: ${info.color}` : ''}">
                <h4 style="color: ${info.color}">${g.name}</h4>
                <p><strong>중앙 OS:</strong> ${info.medianOS}</p>
                <p><strong>절제 후:</strong> ${info.resectionOS}</p>
                ${isCurrent ? `<p style="color: ${info.color}; font-weight: bold;">← 현재</p>` : ''}
            </div>
        `;
    }).join('');
}

function renderDetailTab(patient, results) {
    // Patient Summary
    const bilirubinUmol = convertBilirubinToUmol(patient.bilirubin);
    const summaryEl = document.getElementById('patient-summary');
    summaryEl.innerHTML = `
        <table>
            <tr><td>Albumin</td><td>${patient.albumin} g/dL (${patient.albumin * 10} g/L)</td></tr>
            <tr><td>Bilirubin</td><td>${patient.bilirubin.toFixed(2)} mg/dL (${bilirubinUmol.toFixed(1)} μmol/L)</td></tr>
            <tr><td>INR</td><td>${patient.inr}</td></tr>
            <tr><td>복수</td><td>${ASCITES_LABELS[patient.ascites]}</td></tr>
            <tr><td>간성뇌증</td><td>${ENCEPHALOPATHY_LABELS[patient.encephalopathy]}</td></tr>
            <tr><td>종양 개수</td><td>${patient.tumorCount}개</td></tr>
            <tr><td>최대 크기</td><td>${patient.maxTumorSize} cm</td></tr>
            <tr><td>문맥 침범</td><td>${patient.portalVeinInvasion ? '있음' : '없음'}</td></tr>
            <tr><td>간정맥 침범</td><td>${patient.hepaticVeinInvasion ? '있음' : '없음'}</td></tr>
            <tr><td>간외 전이</td><td>${patient.extrahepaticSpread ? '있음' : '없음'}</td></tr>
            <tr><td>ECOG PS</td><td>${patient.ecogPS}</td></tr>
        </table>
    `;

    // ALBI Calculation
    const bilirubinUmolCalc = results.albi.bilirubinUmol;
    const albuminGL = results.albi.albuminGL;
    const log10Bili = Math.log10(bilirubinUmolCalc);
    const albuminTerm = albuminGL * -0.085;

    const calcEl = document.getElementById('albi-calculation');
    calcEl.textContent = `ALBI = (log₁₀ bilirubin × 0.66) + (albumin × -0.085)

[단위 변환]
Bilirubin: ${patient.bilirubin.toFixed(2)} mg/dL × 17.1 = ${bilirubinUmolCalc.toFixed(1)} μmol/L
Albumin: ${patient.albumin} g/dL × 10 = ${albuminGL.toFixed(0)} g/L

[계산]
ALBI = (log₁₀(${bilirubinUmolCalc.toFixed(1)}) × 0.66) + (${albuminGL.toFixed(0)} × -0.085)
     = (${log10Bili.toFixed(4)} × 0.66) + (${albuminTerm.toFixed(4)})
     = ${(log10Bili * 0.66).toFixed(4)} + ${albuminTerm.toFixed(4)}
     = ${results.albi.score}

[결과]
→ ALBI Grade ${results.albi.grade}
→ mALBI Grade ${results.albi.malbiGrade}`;

    // Child-Pugh Detail
    const cp = results.childPugh;
    const cpDetailEl = document.getElementById('cp-detail');
    cpDetailEl.innerHTML = `
        <table>
            <tr><td>Bilirubin</td><td>${patient.bilirubin.toFixed(2)} mg/dL</td><td>${cp.details.bilirubin}점</td></tr>
            <tr><td>Albumin</td><td>${patient.albumin} g/dL</td><td>${cp.details.albumin}점</td></tr>
            <tr><td>INR</td><td>${patient.inr}</td><td>${cp.details.inr}점</td></tr>
            <tr><td>복수</td><td>${ASCITES_LABELS[patient.ascites]}</td><td>${cp.details.ascites}점</td></tr>
            <tr><td>간성뇌증</td><td>${ENCEPHALOPATHY_LABELS[patient.encephalopathy]}</td><td>${cp.details.encephalopathy}점</td></tr>
            <tr style="font-weight: bold; background: #f0f0f0;">
                <td>총점</td><td></td><td>${cp.score}점 (Class ${cp.className})</td>
            </tr>
        </table>
    `;
}

function handleTabClick(e) {
    const tabId = e.target.dataset.tab;

    // Update buttons
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.classList.toggle('active', btn.dataset.tab === tabId);
    });

    // Update content
    document.querySelectorAll('.tab-content').forEach(content => {
        content.classList.toggle('active', content.id === `${tabId}-tab`);
    });
}
