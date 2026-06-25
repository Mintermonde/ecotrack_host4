let html5QrCode = null;
let cameraRunning = false;
let fileScanner = null;

function initScanner() {
    // Check if we can access camera (secure context: localhost or HTTPS)
    if (!window.isSecureContext) {
        showCameraErrorHint();
    }
}

function showCameraErrorHint() {
    const hint = document.getElementById('cameraErrorHint');
    if (hint) hint.style.display = 'flex';
}

async function toggleCamera() {
    const btnText = document.getElementById('camBtnText');
    
    if (cameraRunning) {
        if (html5QrCode) {
            await html5QrCode.stop();
            html5QrCode = null;
        }
        cameraRunning = false;
        btnText.textContent = 'Запустить камеру';
        document.getElementById('scannerOverlay').style.display = 'flex';
        return;
    }

    // Check secure context
    if (!window.isSecureContext) {
        showCameraErrorHint();
        showStatus('Камера недоступна: откройте сайт через localhost или используйте загрузку фото.', 'error');
        return;
    }

    try {
        html5QrCode = new Html5Qrcode("reader");
        
        const devices = await Html5Qrcode.getCameras();
        if (devices && devices.length) {
            let cameraId = devices[0].id;
            for (const device of devices) {
                if (device.label.toLowerCase().includes('back') || device.label.toLowerCase().includes('задн') || device.label.toLowerCase().includes('environment')) {
                    cameraId = device.id;
                    break;
                }
            }
            
            await html5QrCode.start(
                cameraId,
                {
                    fps: 10,
                    qrbox: { width: 250, height: 150 },
                    aspectRatio: 1.333
                },
                (decodedText, decodedResult) => {
                    onScanSuccess(decodedText);
                },
                (errorMessage) => {
                    // Ignore continuous scan errors
                }
            );
            
            cameraRunning = true;
            btnText.textContent = 'Остановить камеру';
            document.getElementById('scannerOverlay').style.display = 'none';
        } else {
            showStatus('Камера не найдена. Введите штрих-код вручную или загрузите фото.', 'error');
        }
    } catch (err) {
        console.error('Camera error:', err);
        if (err.name === 'NotAllowedError' || err.name === 'PermissionDeniedError') {
            showStatus('Доступ к камере запрещён. Разрешите доступ в настройках браузера или используйте загрузку фото.', 'error');
        } else if (err.name === 'NotFoundError') {
            showStatus('Камера не найдена. Попробуйте загрузить фото штрих-кода.', 'error');
        } else if (err.message && err.message.includes('Https')) {
            showCameraErrorHint();
            showStatus('Камера требует HTTPS. Используйте кнопку «Сфотографировать» ниже.', 'error');
        } else {
            showStatus('Не удалось запустить камеру. Попробуйте загрузить фото штрих-кода.', 'error');
        }
    }
}

function onScanSuccess(barcode) {
    if (html5QrCode && cameraRunning) {
        html5QrCode.stop();
        cameraRunning = false;
        document.getElementById('camBtnText').textContent = 'Запустить камеру';
        document.getElementById('scannerOverlay').style.display = 'flex';
    }
    
    document.getElementById('manualBarcode').value = barcode;
    searchProduct(barcode);
}

// Scan from uploaded file (works on mobile without HTTPS!)
async function scanFile(input) {
    const file = input.files[0];
    if (!file) return;
    
    showStatus('Распознавание штрих-кода на фото...', 'success');
    document.getElementById('resultCard').style.display = 'none';
    
    try {
        if (!fileScanner) {
            fileScanner = new Html5Qrcode("file-reader-dummy");
        }
        
        const decodedText = await fileScanner.scanFile(file, false);
        
        if (decodedText) {
            document.getElementById('manualBarcode').value = decodedText;
            searchProduct(decodedText);
        } else {
            showStatus('Штрих-код не распознан на фото. Попробуйте другое фото или введите вручную.', 'error');
        }
    } catch (err) {
        console.error('File scan error:', err);
        showStatus('Не удалось распознать штрих-код на фото. Попробуйте другое фото или введите вручную.', 'error');
    }
    
    // Reset input so same file can be selected again
    input.value = '';
}

function searchManual() {
    const barcode = document.getElementById('manualBarcode').value.trim();
    if (!barcode) {
        showStatus('Введите штрих-код', 'error');
        return;
    }
    searchProduct(barcode);
}

function fillBarcode(code) {
    document.getElementById('manualBarcode').value = code;
    searchProduct(code);
}

async function searchProduct(barcode) {
    showStatus('Поиск товара...', 'success');
    document.getElementById('resultCard').style.display = 'none';
    
    try {
        const response = await fetch(`/api/scan/${encodeURIComponent(barcode)}`);
        const data = await response.json();
        
        if (data.found && data.product) {
            showProduct(data.product);
        } else {
            showStatus('Товар не найден в базе данных. Попробуйте другой штрих-код.', 'error');
        }
    } catch (err) {
        console.error('Search error:', err);
        showStatus('Ошибка при поиске. Проверьте соединение.', 'error');
    }
}

function showProduct(product) {
    showStatus('Товар найден!', 'success');
    
    const card = document.getElementById('resultCard');
    
    document.getElementById('resultCategory').textContent = product.category || 'Продукт';
    document.getElementById('resultName').textContent = product.name;
    document.getElementById('resultBrand').textContent = product.brand || '';
    
    const gradeEl = document.getElementById('resultGrade');
    gradeEl.textContent = product.eco_grade;
    gradeEl.className = 'eco-grade large';
    if (product.eco_score >= 80) gradeEl.classList.add('grade-a');
    else if (product.eco_score >= 60) gradeEl.classList.add('grade-b');
    else if (product.eco_score >= 40) gradeEl.classList.add('grade-c');
    else gradeEl.classList.add('grade-d');
    
    document.getElementById('resultScore').textContent = product.eco_score;
    
    let desc = 'Низкий';
    if (product.eco_score >= 80) desc = 'Отличный';
    else if (product.eco_score >= 60) desc = 'Хороший';
    else if (product.eco_score >= 40) desc = 'Средний';
    document.getElementById('resultScoreDesc').textContent = desc;
    
    document.getElementById('resultPackaging').textContent = product.packaging_type || '—';
    document.getElementById('resultOrigin').textContent = product.origin || '—';
    
    const recEl = document.getElementById('resultRecyclable');
    if (product.packaging_recyclable) {
        recEl.innerHTML = '<span class="badge-green"><i class="fas fa-recycle"></i> Перерабатывается</span>';
    } else {
        recEl.innerHTML = '<span class="badge-gray"><i class="fas fa-trash"></i> Не перерабатывается</span>';
    }
    
    document.getElementById('resultLink').href = `/product/${product.id}`;
    
    const iconMap = {
        'Молочные продукты': 'cheese',
        'Напитки': 'mug-hot',
        'Бакалея': 'shopping-bag',
        'Снеки и сладости': 'cookie-bite',
        'Мясо и рыба': 'fish',
        'Фрукты и овощи': 'apple-whole',
        'Хлеб и выпечка': 'bread-slice',
        'Бытовая химия': 'spray-can'
    };
    const icon = iconMap[product.category] || 'box';
    document.getElementById('resultImagePlaceholder').innerHTML = `<i class="fas fa-${icon}"></i>`;
    
    card.style.display = 'grid';
    card.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

function showStatus(message, type) {
    const el = document.getElementById('resultStatus');
    el.textContent = message;
    el.className = 'result-status ' + type;
    document.getElementById('scanResult').style.display = 'block';
}

// Initialize on load
document.addEventListener('DOMContentLoaded', initScanner);
