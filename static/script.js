/* ============================================================
   JS — TextVerify: AI & Plagiarism Checker
   Интерактивность, анимации, API-запросы
   ============================================================ */

'use strict';

class TextVerifier {
    constructor() {
        // DOM элементы
        this.textInput = document.getElementById('textInput');
        this.checkBtn = document.getElementById('checkBtn');
        this.clearBtn = document.getElementById('clearBtn');
        this.wordCount = document.getElementById('wordCount');
        this.loadingSection = document.getElementById('loadingSection');
        this.resultsSection = document.getElementById('resultsSection');
        this.errorSection = document.getElementById('errorSection');
        this.errorMessage = document.getElementById('errorMessage');
        this.retryBtn = document.getElementById('retryBtn');
        this.toggleAiDetails = document.getElementById('toggleAiDetails');
        this.aiDetailsBody = document.getElementById('aiDetailsBody');
        
        // Элементы результатов
        this.aiPercentage = document.getElementById('aiPercentage');
        this.aiBarFill = document.getElementById('aiBarFill');
        this.aiVerdict = document.getElementById('aiVerdict');
        this.plagiarismPercentage = document.getElementById('plagiarismPercentage');
        this.plagiarismBarFill = document.getElementById('plagiarismBarFill');
        this.plagiarismVerdict = document.getElementById('plagiarismVerdict');
        this.originalityPercentage = document.getElementById('originalityPercentage');
        this.originalityBarFill = document.getElementById('originalityBarFill');
        this.originalityVerdict = document.getElementById('originalityVerdict');
        this.checkDate = document.getElementById('checkDate');
        this.aiMetrics = document.getElementById('aiMetrics');
        this.markersList = document.getElementById('markersList');
        this.markersSection = document.getElementById('markersSection');
        this.matchesList = document.getElementById('matchesList');
        this.matchesCount = document.getElementById('matchesCount');
        this.noMatches = document.getElementById('noMatches');
        this.textStats = document.getElementById('textStats');
        
        // Состояние
        this.isChecking = false;
        
        this.init();
    }
    
    init() {
        // Создаём фоновые частицы
        this.createParticles();
        
        // Слушатели событий
        this.textInput.addEventListener('input', () => this.onTextInput());
        this.checkBtn.addEventListener('click', () => this.checkText());
        this.clearBtn.addEventListener('click', () => this.clearText());
        this.retryBtn.addEventListener('click', () => this.checkText());
        
        if (this.toggleAiDetails) {
            this.toggleAiDetails.addEventListener('click', () => this.toggleDetails());
        }
        
        // Ctrl+Enter для отправки
        this.textInput.addEventListener('keydown', (e) => {
            if (e.ctrlKey && e.key === 'Enter' && !this.checkBtn.disabled) {
                this.checkText();
            }
        });
        
        // Проверка здоровья сервера
        this.checkHealth();
    }
    
    createParticles() {
        const container = document.getElementById('particles');
        const count = 30;
        
        for (let i = 0; i < count; i++) {
            const particle = document.createElement('div');
            particle.className = 'particle';
            particle.style.left = Math.random() * 100 + '%';
            particle.style.top = Math.random() * 100 + '%';
            particle.style.width = (Math.random() * 3 + 2) + 'px';
            particle.style.height = particle.style.width;
            particle.style.animationDuration = (Math.random() * 20 + 15) + 's';
            particle.style.animationDelay = (Math.random() * 20) + 's';
            particle.style.opacity = Math.random() * 0.5 + 0.1;
            container.appendChild(particle);
        }
    }
    
    onTextInput() {
        const text = this.textInput.value;
        const words = text.trim() ? text.trim().split(/\s+/).length : 0;
        this.wordCount.textContent = words;
        
        // Активируем кнопку если текст достаточно длинный
        this.checkBtn.disabled = text.trim().length < 20;
    }
    
    clearText() {
        this.textInput.value = '';
        this.wordCount.textContent = '0';
        this.checkBtn.disabled = true;
        this.resultsSection.style.display = 'none';
        this.errorSection.style.display = 'none';
        this.textInput.focus();
    }
    
    async checkHealth() {
        try {
            const response = await fetch('/api/health');
            const data = await response.json();
            
            const statusDot = document.getElementById('statusDot');
            const statusText = document.getElementById('statusText');
            
            if (data.status === 'ok') {
                statusDot.style.background = '#43e97b';
                statusText.textContent = 'Сервер работает';
            }
        } catch (e) {
            const statusDot = document.getElementById('statusDot');
            const statusText = document.getElementById('statusText');
            statusDot.style.background = '#f5576c';
            statusText.textContent = 'Сервер недоступен';
        }
    }
    
    async checkText() {
        if (this.isChecking) return;
        
        const text = this.textInput.value.trim();
        if (text.length < 20) {
            this.showError('Текст слишком короткий. Введите минимум 20 символов.');
            return;
        }
        
        this.isChecking = true;
        this.checkBtn.disabled = true;
        this.checkBtn.innerHTML = `
            <div class="loading__spinner" style="width:18px;height:18px;border-width:2px;"></div>
            Проверяем...
        `;
        
        // Показываем загрузку
        this.resultsSection.style.display = 'none';
        this.errorSection.style.display = 'none';
        this.loadingSection.style.display = 'block';
        
        // Плавный скролл к загрузке
        this.loadingSection.scrollIntoView({ behavior: 'smooth', block: 'center' });
        
        try {
            const response = await fetch('/api/check', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ text: text })
            });
            
            if (!response.ok) {
                const errorData = await response.json();
                throw new Error(errorData.error || 'Ошибка сервера');
            }
            
            const data = await response.json();
            
            // Небольшая задержка для анимации
            await this.sleep(800);
            
            this.loadingSection.style.display = 'none';
            this.displayResults(data);
            
        } catch (error) {
            this.loadingSection.style.display = 'none';
            this.showError(error.message || 'Произошла ошибка при проверке текста. Попробуйте снова.');
        } finally {
            this.isChecking = false;
            this.checkBtn.disabled = false;
            this.checkBtn.innerHTML = `
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z"/>
                </svg>
                Проверить текст
            `;
        }
    }
    
    displayResults(data) {
        // Показываем секцию результатов
        this.resultsSection.style.display = 'block';
        this.resultsSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
        
        // Дата проверки
        const now = new Date();
        this.checkDate.textContent = now.toLocaleString('ru-RU', {
            day: 'numeric', month: 'long', year: 'numeric',
            hour: '2-digit', minute: '2-digit'
        });
        
        // AI анализ
        const ai = data.ai_analysis;
        this.animateNumber(this.aiPercentage, ai.ai_probability, '%');
        this.animateBar(this.aiBarFill, ai.ai_probability);
        this.aiVerdict.textContent = ai.verdict;
        
        // Плагиат
        const plag = data.plagiarism_analysis;
        this.animateNumber(this.plagiarismPercentage, plag.plagiarism_percentage, '%');
        this.animateBar(this.plagiarismBarFill, plag.plagiarism_percentage);
        this.plagiarismVerdict.textContent = this.getPlagiarismVerdict(plag.plagiarism_percentage);
        
        // Оригинальность
        const orig = data.overall_score;
        this.animateNumber(this.originalityPercentage, orig.originality_score, '%');
        this.animateBar(this.originalityBarFill, orig.originality_score);
        this.originalityVerdict.textContent = this.getOriginalityVerdict(orig.originality_score);
        
        // Детальный AI анализ
        this.displayAiDetails(ai);
        
        // Совпадения
        this.displayMatches(plag);
        
        // Статистика текста
        this.displayStats(data);
        
        // Анимация появления карточек
        document.querySelectorAll('.score-card').forEach((card, i) => {
            card.style.animation = `fadeInUp 0.5s ease ${i * 0.1}s forwards`;
            card.style.opacity = '0';
        });
    }
    
    displayAiDetails(ai) {
        if (!ai.details || ai.details.error) {
            this.aiMetrics.innerHTML = '<p style="color: var(--text-muted);">Детальный анализ недоступен</p>';
            return;
        }
        
        const details = ai.details;
        
        const metrics = [
            { label: 'Перплексия', value: details.perplexity_score + '%', bar: details.perplexity_score, desc: 'Низкая = AI' },
            { label: 'Burstiness', value: details.burstiness_score + '%', bar: details.burstiness_score, desc: 'Низкая = AI' },
            { label: 'Энтропия', value: details.entropy_score + '%', bar: details.entropy_score, desc: 'Низкая = AI' },
            { label: 'AI-маркеры', value: details.marker_score + '%', bar: details.marker_score, desc: 'Маркеры в тексте' },
            { label: 'Слова-паразиты', value: details.filler_ratio + '%', bar: details.filler_ratio, desc: 'Шаблонные фразы' },
            { label: 'Повторяемость', value: details.repetitiveness + '%', bar: details.repetitiveness, desc: 'Повторы структур' },
        ];
        
        this.aiMetrics.innerHTML = metrics.map((m, i) => `
            <div class="metric-item fade-in-up" style="animation-delay: ${i * 0.05}s">
                <div class="metric-item__label">${m.label}</div>
                <div class="metric-item__value">${m.value}</div>
                <div class="metric-item__bar">
                    <div class="metric-item__bar-fill" style="width: 0%;" data-target="${m.bar}"></div>
                </div>
                <div style="font-size: 11px; color: var(--text-muted); margin-top: 4px;">${m.desc}</div>
            </div>
        `).join('');
        
        // Анимируем бары метрик
        setTimeout(() => {
            document.querySelectorAll('.metric-item__bar-fill').forEach(bar => {
                const target = parseFloat(bar.dataset.target);
                bar.style.width = target + '%';
            });
        }, 300);
        
        // Маркеры
        if (details.markers_found && details.markers_found.length > 0) {
            this.markersSection.style.display = 'block';
            this.markersList.innerHTML = details.markers_found.map(m => `
                <span class="marker-tag">
                    ${m.phrase}
                    <span class="marker-tag__count">${m.count}</span>
                </span>
            `).join('');
        } else {
            this.markersSection.style.display = 'none';
        }
    }
    
    displayMatches(plag) {
        if (plag.matches && plag.matches.length > 0) {
            this.matchesList.style.display = 'flex';
            this.noMatches.style.display = 'none';
            this.matchesCount.textContent = plag.matches.length + ' совпадений';
            
            this.matchesList.innerHTML = plag.matches.map((match, i) => `
                <div class="match-item fade-in-up" style="animation-delay: ${i * 0.05}s">
                    <div class="match-item__header">
                        <div class="match-item__title">${match.title || 'Без названия'}</div>
                        <div class="match-item__percentage">${match.match_percentage}%</div>
                    </div>
                    <div class="match-item__url">
                        <a href="${match.url}" target="_blank" rel="noopener noreferrer" style="color: #667eea; text-decoration: none;">
                            ${match.url}
                        </a>
                    </div>
                    <div class="match-item__snippet">${match.snippet || 'Нет описания'}</div>
                    <div class="match-item__phrase">Совпадающая фраза: «${match.phrase}»</div>
                    <div class="match-item__source">Источник: ${match.source || 'Интернет'}</div>
                </div>
            `).join('');
        } else {
            this.matchesList.style.display = 'none';
            this.noMatches.style.display = 'block';
            this.matchesCount.textContent = '0 совпадений';
        }
    }
    
    displayStats(data) {
        const ai = data.ai_analysis;
        const details = ai.details || {};
        
        const stats = [
            { label: 'Длина текста', value: data.text_length + ' симв.' },
            { label: 'Всего слов', value: details.total_words || '—' },
            { label: 'Предложений', value: details.total_sentences || '—' },
            { label: 'Проверено фраз', value: (data.plagiarism_analysis.phrases_checked || 0) + '' },
            { label: 'Найдено совпадений', value: (data.plagiarism_analysis.matches ? data.plagiarism_analysis.matches.length : 0) + '' },
            { label: 'AI-маркеров', value: (details.markers_found ? details.markers_found.length : 0) + '' },
        ];
        
        this.textStats.innerHTML = stats.map(s => `
            <div class="stat-item">
                <span class="stat-item__value">${s.value}</span>
                <span class="stat-item__label">${s.label}</span>
            </div>
        `).join('');
    }
    
    animateNumber(element, target, suffix) {
        const start = 0;
        const duration = 1500;
        const startTime = performance.now();
        
        const animate = (currentTime) => {
            const elapsed = currentTime - startTime;
            const progress = Math.min(elapsed / duration, 1);
            
            // Ease out cubic
            const eased = 1 - Math.pow(1 - progress, 3);
            const current = start + (target - start) * eased;
            
            element.textContent = current.toFixed(1) + suffix;
            
            if (progress < 1) {
                requestAnimationFrame(animate);
            } else {
                element.textContent = target.toFixed(1) + suffix;
            }
        };
        
        requestAnimationFrame(animate);
    }
    
    animateBar(element, target) {
        setTimeout(() => {
            element.style.width = target + '%';
        }, 200);
    }
    
    getPlagiarismVerdict(percentage) {
        if (percentage >= 50) return 'Высокий уровень заимствований';
        if (percentage >= 25) return 'Средний уровень заимствований';
        if (percentage >= 10) return 'Низкий уровень заимствований';
        return 'Оригинальный текст';
    }
    
    getOriginalityVerdict(score) {
        if (score >= 80) return 'Высокая оригинальность';
        if (score >= 50) return 'Средняя оригинальность';
        if (score >= 25) return 'Низкая оригинальность';
        return 'Требуется доработка';
    }
    
    toggleDetails() {
        if (this.aiDetailsBody) {
            const isHidden = this.aiDetailsBody.style.display === 'none';
            this.aiDetailsBody.style.display = isHidden ? 'block' : 'none';
            
            const icon = this.toggleAiDetails.querySelector('svg');
            if (icon) {
                icon.style.transform = isHidden ? 'rotate(0deg)' : 'rotate(180deg)';
                icon.style.transition = 'transform 0.3s ease';
            }
        }
    }
    
    showError(message) {
        this.errorSection.style.display = 'block';
        this.errorMessage.textContent = message;
        this.errorSection.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }
    
    sleep(ms) {
        return new Promise(resolve => setTimeout(resolve, ms));
    }
}

// Инициализация при загрузке страницы
document.addEventListener('DOMContentLoaded', () => {
    new TextVerifier();
});