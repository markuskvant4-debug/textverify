#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Сервер для проверки текста на плагиат и AI-генерацию.
Реальный анализ текста с поиском в интернете.
"""

import os
import re
import math
import hashlib
import urllib.parse
import json
import time
import random
from collections import Counter
from flask import Flask, request, jsonify, render_template
from flask_cors import CORS

# Для веб-поиска
try:
    import requests
    from bs4 import BeautifulSoup
    WEB_SCRAPING_AVAILABLE = True
except ImportError:
    WEB_SCRAPING_AVAILABLE = False

# DuckDuckGo Search API (новый пакет ddgs)
try:
    from ddgs import DDGS
    DDGS_AVAILABLE = True
except ImportError:
    try:
        from duckduckgo_search import DDGS
        DDGS_AVAILABLE = True
    except ImportError:
        DDGS_AVAILABLE = False

app = Flask(__name__)
CORS(app)

# ============================================================
# AI ДЕТЕКТОР — продвинутый статистический анализ
# ============================================================

class AIDetector:
    """
    Продвинутый AI-детектор на основе:
    - Перплексия (n-граммная модель)
    - Burstiness (вариативность длины предложений)
    - Лексическое разнообразие (TTR, энтропия)
    - Частотный анализ (распределение Ципфа)
    - AI-маркеры и шаблонные фразы
    - Синтаксический анализ (структура предложений)
    - Повторяемость n-грамм
    """
    
    # AI-маркеры — типичные фразы нейросетей (расширенный список)
    AI_MARKERS = [
        'в данном контексте', 'следует отметить', 'необходимо подчеркнуть',
        'важно отметить', 'стоит отметить', 'представляет собой',
        'является важным', 'играет ключевую роль', 'на сегодняшний день',
        'в современном мире', 'данный подход', 'данная статья',
        'в рамках данного', 'с точки зрения', 'таким образом',
        'в свою очередь', 'вместе с тем', 'в то же время',
        'прежде всего', 'в первую очередь', 'кроме того',
        'более того', 'помимо этого', 'следует учитывать',
        'необходимо учитывать', 'важно понимать', 'стоит учитывать',
        'как правило', 'в большинстве случаев', 'в целом',
        'в частности', 'в данном случае', 'при этом',
        'однако', 'также', 'кроме того', 'помимо этого',
        'в контексте', 'с учётом', 'исходя из',
        'на основании', 'в соответствии с', 'по мнению',
        'согласно', 'благодаря', 'в связи с',
        'в результате', 'в процессе', 'в ходе',
        'на основе', 'по мере', 'в условиях',
        'в рамках', 'в области', 'в сфере',
        'в направлении', 'в плане', 'в отношении',
        'в разрезе', 'в аспекте', 'в ключе',
        'предоставляет возможность', 'открывает новые возможности',
        'позволяет сделать вывод', 'можно сделать вывод',
        'подводя итог', 'в заключение', 'резюмируя',
        'обобщая вышесказанное', 'таким образом можно',
        'данные показывают', 'исследование показывает',
        'анализ показывает', 'результаты показывают',
        'следует обратить внимание', 'заслуживает внимания',
        'представляет интерес', 'имеет значение',
        'оказывает влияние', 'оказывает воздействие',
        'способствует развитию', 'способствует повышению',
        'ведёт к улучшению', 'приводит к повышению',
        'является основой', 'является фундаментом',
        'служит основой', 'служит примером',
        'находит применение', 'получает распространение',
        'широко используется', 'широко применяется',
        'активно используется', 'активно применяется',
        'эффективность', 'оптимизация', 'инновационный',
        'цифровая трансформация', 'цифровизация',
        'имплементация', 'реализация', 'внедрение',
        'комплексный подход', 'системный подход',
        'интегрированный подход', 'целостный подход',
        'ключевой аспект', 'ключевой элемент',
        'основной элемент', 'важнейший элемент',
        'существенный фактор', 'значительный фактор',
        'определяющий фактор', 'решающий фактор',
        'необходимо отметить', 'следует подчеркнуть',
        'важно подчеркнуть', 'стоит подчеркнуть',
        'нельзя не отметить', 'нельзя не упомянуть',
        'следует обратить', 'стоит обратить',
        'необходимо обратить', 'хочется отметить',
        'хотелось бы отметить', 'хотелось бы подчеркнуть',
        'в данной статье', 'в данной работе',
        'в данном исследовании', 'в данной области',
        'представляет собой важный', 'представляет собой сложный',
        'является одним из', 'является частью',
        'состоит из', 'включает в себя',
        'характеризуется', 'отличается',
        'обладает рядом', 'имеет ряд',
        'существует несколько', 'выделяют несколько',
        'можно выделить', 'можно отметить',
        'следует выделить', 'следует различать',
        'необходимо различать', 'важно различать',
        'в зависимости от', 'в зависимости от',
        'в соответствии с', 'согласно',
        'на основании', 'исходя из',
        'с учётом', 'с учётом того',
        'при условии', 'при наличии',
        'в случае', 'в случае если',
        'в процессе', 'в ходе',
        'в рамках', 'в контексте',
        'в свете', 'в аспекте',
        'в разрезе', 'в плане',
        'в направлении', 'в области',
        'в сфере', 'в части',
        'по мере', 'по ходу',
        'по направлению', 'по сравнению',
        'по отношению', 'по поводу',
        'по вопросу', 'по теме',
        'по данному', 'по этому',
        'по следующему', 'по указанному',
        'по приведённому', 'по описанному',
        'по представленному', 'по рассмотренному',
        'по анализируемому', 'по исследуемому',
        'по изучаемому', 'по рассматриваемому',
    ]
    
    # Слова-парашюты (filler words), типичные для AI
    FILLER_WORDS = [
        'является', 'представляет', 'составляет', 'содержит',
        'включает', 'обладает', 'характеризуется', 'отличается',
        'используется', 'применяется', 'реализуется', 'осуществляется',
        'обеспечивает', 'позволяет', 'способствует', 'предоставляет',
        'данный', 'данная', 'данное', 'данные', 'данного',
        'данному', 'данным', 'данной', 'данные',
        'соответствующий', 'соответствующая', 'соответствующее',
        'соответствующие', 'соответствующего', 'соответствующей',
        'определённый', 'определённая', 'определённое', 'определённые',
        'некоторый', 'некоторая', 'некоторое', 'некоторые',
        'различный', 'различная', 'различное', 'различные',
        'следующий', 'следующая', 'следующее', 'следующие',
        'вышеуказанный', 'вышеуказанная', 'вышеуказанное',
        'вышеупомянутый', 'вышеупомянутая', 'вышеупомянутое',
        'нижеследующий', 'нижеследующая', 'нижеследующее',
        'вышеописанный', 'вышеописанная', 'вышеописанное',
        'упомянутый', 'упомянутая', 'упомянутое', 'упомянутые',
        'подобный', 'подобная', 'подобное', 'подобные',
        'соответствующим', 'соответствующей', 'соответствующих',
        'определённым', 'определённой', 'определённых',
        'некоторым', 'некоторой', 'некоторых',
        'различным', 'различной', 'различных',
        'следующим', 'следующей', 'следующих',
    ]
    
    @staticmethod
    def clean_text(text):
        """Очистка текста от лишних символов."""
        text = re.sub(r'\s+', ' ', text).strip()
        return text
    
    @staticmethod
    def get_sentences(text):
        """Разбивка на предложения."""
        # Учитываем многоточия, вопросительные и восклицательные знаки
        sentences = re.split(r'(?<=[.!?…])\s+', text)
        sentences = [s.strip() for s in sentences if len(s.strip()) > 5]
        return sentences if sentences else [text]
    
    @staticmethod
    def get_words(text):
        """Получение списка слов (только буквы)."""
        words = re.findall(r'[а-яёА-ЯЁa-zA-Z]+', text.lower())
        return words
    
    @staticmethod
    def get_ngrams(words, n):
        """Получение n-грамм из списка слов."""
        return [' '.join(words[i:i+n]) for i in range(len(words)-n+1)]
    
    @staticmethod
    def calculate_perplexity(text):
        """
        Перплексия на основе триграмм.
        AI-текст: низкая перплексия (очень предсказуем).
        Человеческий текст: высокая перплексия.
        """
        words = AIDetector.get_words(text)
        if len(words) < 10:
            return 0.5
        
        # Строим модель триграмм
        trigrams = AIDetector.get_ngrams(words, 3)
        bigrams = AIDetector.get_ngrams(words, 2)
        
        if len(trigrams) < 2 or len(bigrams) < 2:
            return 0.5
        
        trigram_freq = Counter(trigrams)
        bigram_freq = Counter(bigrams)
        
        # Вычисляем перплексию
        log_prob_sum = 0
        n = 0
        
        for i in range(len(words) - 2):
            trigram = ' '.join(words[i:i+3])
            bigram = ' '.join(words[i:i+2])
            
            trigram_count = trigram_freq.get(trigram, 0)
            bigram_count = bigram_freq.get(bigram, 0)
            
            # Лапласовское сглаживание
            vocab_size = len(set(words))
            prob = (trigram_count + 1) / (bigram_count + vocab_size) if (bigram_count + vocab_size) > 0 else 0.001
            
            if prob > 0:
                log_prob_sum += math.log2(prob)
                n += 1
        
        if n == 0:
            return 0.5
        
        avg_log_prob = log_prob_sum / n
        perplexity = 2 ** (-avg_log_prob)
        
        # Нормализация: для русского текста
        # Человек: перплексия > 20-50
        # AI: перплексия < 10-15
        normalized = min(perplexity / 40, 1.0)
        
        return normalized
    
    @staticmethod
    def calculate_burstiness(text):
        """
        Burstiness — вариативность длины предложений.
        Человек: чередует короткие и длинные предложения.
        AI: все предложения примерно одинаковой длины.
        """
        sentences = AIDetector.get_sentences(text)
        if len(sentences) < 3:
            return 0.5
        
        lengths = [len(s.split()) for s in sentences]
        mean = sum(lengths) / len(lengths)
        if mean == 0:
            return 0.5
        
        variance = sum((l - mean) ** 2 for l in lengths) / len(lengths)
        std_dev = math.sqrt(variance)
        
        # Коэффициент вариации
        cv = std_dev / mean if mean > 0 else 0
        
        # AI: CV < 0.5-0.6, Человек: CV > 0.8-1.0
        # Чем выше CV, тем больше похоже на человека
        burstiness = min(cv / 1.2, 1.0)
        
        return burstiness
    
    @staticmethod
    def calculate_ttr(text):
        """
        Type-Token Ratio — лексическое разнообразие.
        AI: часто использует ограниченный словарь.
        Человек: более разнообразный словарь.
        """
        words = AIDetector.get_words(text)
        if len(words) < 10:
            return 0.5
        
        unique_words = set(words)
        ttr = len(unique_words) / len(words)
        
        # TTR > 0.6 = человеческий текст (высокое разнообразие)
        # TTR < 0.4 = AI текст (низкое разнообразие)
        return ttr
    
    @staticmethod
    def calculate_zipf_deviation(text):
        """
        Отклонение от распределения Ципфа.
        AI-тексты часто имеют аномальное распределение частот слов.
        """
        words = AIDetector.get_words(text)
        if len(words) < 20:
            return 0.5
        
        word_freq = Counter(words)
        if not word_freq:
            return 0.5
        
        # Сортируем по частоте
        sorted_freqs = sorted(word_freq.values(), reverse=True)
        
        if len(sorted_freqs) < 2:
            return 0.5
        
        # В реальном тексте: freq ~ 1/rank
        # Вычисляем отклонение от идеального Ципфа
        total = sum(sorted_freqs)
        if total == 0:
            return 0.5
        
        # Нормализованные частоты
        probs = [f / total for f in sorted_freqs[:20]]  # топ-20
        
        if len(probs) < 2:
            return 0.5
        
        # Идеальное распределение Ципфа
        zipf_probs = [1/(i+1) for i in range(len(probs))]
        zipf_sum = sum(zipf_probs)
        zipf_probs = [z / zipf_sum for z in zipf_probs]
        
        # Вычисляем KL-дивергенцию
        kl_div = 0
        for p, q in zip(probs, zipf_probs):
            if p > 0 and q > 0:
                kl_div += p * math.log2(p / q)
        
        # Нормализация
        # Высокая KL-дивергенция = аномальное распределение = возможно AI
        deviation = min(kl_div / 2.0, 1.0)
        
        return deviation
    
    @staticmethod
    def count_ai_markers(text):
        """Подсчёт AI-маркеров в тексте."""
        text_lower = text.lower()
        count = 0
        found_markers = []
        
        for marker in AIDetector.AI_MARKERS:
            if marker in text_lower:
                occurrences = text_lower.count(marker)
                count += occurrences
                if occurrences > 0:
                    found_markers.append({'phrase': marker, 'count': occurrences})
        
        return count, found_markers
    
    @staticmethod
    def count_filler_words(text):
        """Подсчёт слов-паразитов."""
        words = AIDetector.get_words(text)
        if not words:
            return 0, []
        
        count = 0
        found_fillers = []
        word_count = Counter(words)
        
        for filler in AIDetector.FILLER_WORDS:
            if filler in word_count:
                c = word_count[filler]
                count += c
                found_fillers.append({'word': filler, 'count': c})
        
        total_words = len(words)
        ratio = count / total_words if total_words > 0 else 0
        
        return ratio, found_fillers
    
    @staticmethod
    def analyze_repetitiveness(text):
        """
        Анализ повторяемости структур.
        AI часто повторяет одни и те же конструкции.
        """
        sentences = AIDetector.get_sentences(text)
        if len(sentences) < 3:
            return 0
        
        # Анализируем начала предложений (первые 2-3 слова)
        starts = []
        for s in sentences:
            words = s.split()
            if len(words) >= 2:
                starts.append(' '.join(words[:2]))
        
        if not starts:
            return 0
        
        start_freq = Counter(starts)
        total = len(starts)
        
        # Доля уникальных начал
        unique_starts = len(start_freq)
        uniqueness = unique_starts / total if total > 0 else 1
        
        # Доля повторяющихся начал
        repeated_count = sum(c - 1 for c in start_freq.values() if c > 1)
        repetition_ratio = repeated_count / total if total > 0 else 0
        
        # Комбинируем: низкая уникальность + высокая повторяемость = AI
        repetitiveness = (1 - uniqueness) * 0.5 + repetition_ratio * 0.5
        
        return min(repetitiveness * 2, 1.0)
    
    @staticmethod
    def analyze_sentence_structure(text):
        """
        Анализ структуры предложений.
        AI: все предложения примерно одинаковой длины.
        Человек: есть короткие и длинные предложения.
        """
        sentences = AIDetector.get_sentences(text)
        if len(sentences) < 3:
            return 0.5
        
        lengths = [len(s.split()) for s in sentences]
        mean = sum(lengths) / len(lengths)
        if mean == 0:
            return 0.5
        
        # Считаем долю предложений, длина которых близка к средней
        similar = sum(1 for l in lengths if abs(l - mean) / mean < 0.3)
        similarity_ratio = similar / len(lengths)
        
        # Высокая похожесть = AI
        return similarity_ratio
    
    @staticmethod
    def analyze_punctuation(text):
        """
        Анализ пунктуации.
        AI: использует ограниченный набор знаков препинания.
        Человек: более разнообразная пунктуация.
        """
        # Считаем разные типы знаков препинания
        punctuation = re.findall(r'[.,!?;:—\-()""«»…]', text)
        if not punctuation:
            return 0.5
        
        punct_types = set(punctuation)
        diversity = len(punct_types) / 10  # максимум 10 типов
        
        # Считаем соотношение знаков к длине текста
        ratio = len(punctuation) / max(len(text), 1) * 100
        
        # AI: ratio < 3-4%, Человек: ratio > 5-7%
        punct_score = 1 - min(ratio / 10, 1.0) if ratio < 5 else min((ratio - 5) / 10, 1.0)
        
        # Комбинируем
        return (1 - diversity) * 0.3 + punct_score * 0.7
    
    @classmethod
    def detect(cls, text):
        """
        Главный метод детекции AI.
        Возвращает словарь с результатами анализа.
        """
        text = cls.clean_text(text)
        if not text or len(text) < 20:
            return {
                'ai_probability': 0,
                'human_probability': 0,
                'details': {
                    'error': 'Текст слишком короткий (минимум 20 символов)'
                }
            }
        
        words = cls.get_words(text)
        sentences = cls.get_sentences(text)
        
        if not words or len(words) < 5:
            return {
                'ai_probability': 0,
                'human_probability': 0,
                'details': {
                    'error': 'Текст содержит слишком мало слов'
                }
            }
        
        # ============================================================
        # 1. Перплексия (вес 0.15)
        # Низкая перплексия = AI, высокая = человек
        # ============================================================
        perplexity = cls.calculate_perplexity(text)
        perplexity_score = 1 - perplexity  # чем ниже перплексия, тем выше AI-скор
        
        # ============================================================
        # 2. Burstiness (вес 0.10)
        # Низкий burstiness = AI, высокий = человек
        # ============================================================
        burstiness = cls.calculate_burstiness(text)
        burstiness_score = 1 - burstiness
        
        # ============================================================
        # 3. TTR — лексическое разнообразие (вес 0.10)
        # Низкий TTR = AI, высокий = человек
        # ============================================================
        ttr = cls.calculate_ttr(text)
        ttr_score = 1 - ttr
        
        # ============================================================
        # 4. Отклонение от Ципфа (вес 0.10)
        # Высокое отклонение = AI
        # ============================================================
        zipf_deviation = cls.calculate_zipf_deviation(text)
        
        # ============================================================
        # 5. AI-маркеры (вес 0.30) — увеличен вес!
        # ============================================================
        marker_count, found_markers = cls.count_ai_markers(text)
        total_words = len(words)
        marker_density = marker_count / (total_words / 100) if total_words > 0 else 0
        marker_score = min(marker_density / 2, 1.0)  # 2 маркера на 100 слов = 100% AI (было 3)
        
        # ============================================================
        # 6. Слова-паразиты (вес 0.15) — увеличен вес!
        # ============================================================
        filler_ratio, found_fillers = cls.count_filler_words(text)
        filler_score = min(filler_ratio * 5, 1.0)  # более чувствительно (было *8)
        
        # ============================================================
        # 7. Повторяемость структур (вес 0.10)
        # ============================================================
        repetitiveness = cls.analyze_repetitiveness(text)
        
        # ============================================================
        # 8. Структура предложений (вес 0.10) — увеличен вес!
        # ============================================================
        structure_score = cls.analyze_sentence_structure(text)
        
        # ============================================================
        # Взвешенная сумма
        # ============================================================
        weights = {
            'perplexity': 0.15,
            'burstiness': 0.10,
            'ttr': 0.10,
            'zipf': 0.10,
            'markers': 0.30,
            'fillers': 0.15,
            'repetitiveness': 0.10,
            'structure': 0.10
        }
        
        ai_score = (
            perplexity_score * weights['perplexity'] +
            burstiness_score * weights['burstiness'] +
            ttr_score * weights['ttr'] +
            zipf_deviation * weights['zipf'] +
            marker_score * weights['markers'] +
            filler_score * weights['fillers'] +
            repetitiveness * weights['repetitiveness'] +
            structure_score * weights['structure']
        )
        
        # Преобразуем в проценты
        ai_probability = round(ai_score * 100, 1)
        human_probability = round((1 - ai_score) * 100, 1)
        
        # Определяем вердикт (снижен порог для human)
        if ai_probability >= 80:
            verdict = 'С высокой вероятностью текст написан нейросетью'
            verdict_level = 'ai'
        elif ai_probability >= 60:
            verdict = 'Текст очень похож на сгенерированный нейросетью'
            verdict_level = 'likely_ai'
        elif ai_probability >= 40:
            verdict = 'Текст имеет признаки AI-генерации'
            verdict_level = 'maybe_ai'
        elif ai_probability >= 15:
            verdict = 'Текст имеет слабые признаки AI-генерации'
            verdict_level = 'weak_ai'
        else:
            verdict = 'Текст с высокой вероятностью написан человеком'
            verdict_level = 'human'
        
        return {
            'ai_probability': ai_probability,
            'human_probability': human_probability,
            'verdict': verdict,
            'verdict_level': verdict_level,
            'details': {
                'total_words': total_words,
                'total_sentences': len(sentences),
                'perplexity_score': round(perplexity * 100, 1),
                'burstiness_score': round(burstiness * 100, 1),
                'ttr_score': round(ttr * 100, 1),
                'zipf_deviation': round(zipf_deviation * 100, 1),
                'marker_score': round(marker_score * 100, 1),
                'markers_found': found_markers[:15],
                'filler_ratio': round(filler_ratio * 100, 1),
                'fillers_found': found_fillers[:10],
                'repetitiveness': round(repetitiveness * 100, 1),
                'structure_score': round(structure_score * 100, 1),
            }
        }


# ============================================================
# ПЛАГИАТ-ДЕТЕКТОР — поиск через DuckDuckGo
# ============================================================

class PlagiarismDetector:
    """
    Поиск плагиата через DuckDuckGo Search API.
    Использует duckduckgo_search.DDGS для реального поиска.
    """
    
    @staticmethod
    def extract_phrases(text):
        """
        Извлечение фраз из текста для поиска.
        Берёт уникальные, длинные фрагменты текста.
        """
        text = re.sub(r'\s+', ' ', text).strip()
        
        if len(text) < 30:
            return [text] if text else []
        
        # Разбиваем на предложения
        sentences = re.split(r'(?<=[.!?…])\s+', text)
        sentences = [s.strip() for s in sentences if len(s.strip()) > 15]
        
        if not sentences:
            sentences = [text]
        
        phrases = []
        
        for sentence in sentences:
            # Убираем пунктуацию
            clean = re.sub(r'[^\w\sёЁа-яА-Яa-zA-Z]', ' ', sentence)
            clean = re.sub(r'\s+', ' ', clean).strip()
            words = clean.split()
            
            if len(words) < 4:
                continue
            
            # Берём предложение целиком (если не слишком длинное)
            if len(words) <= 8:
                phrases.append(clean)
            else:
                # Разбиваем на перекрывающиеся фразы по 6-8 слов
                for start in range(0, len(words) - 5, 3):
                    for length in [6, 8]:
                        if start + length <= len(words):
                            phrase = ' '.join(words[start:start+length])
                            if len(phrase) > 25:
                                phrases.append(phrase)
        
        # Удаляем дубликаты
        seen = set()
        unique = []
        for p in phrases:
            if p not in seen:
                seen.add(p)
                unique.append(p)
        
        # Выбираем самые длинные и разнообразные (максимум 6)
        if len(unique) > 6:
            unique.sort(key=len, reverse=True)
            
            selected = []
            for phrase in unique:
                words_in_phrase = set(phrase.split())
                overlap = False
                for sel in selected:
                    sel_words = set(sel.split())
                    common = words_in_phrase & sel_words
                    if len(common) / max(len(words_in_phrase), len(sel_words), 1) > 0.4:
                        overlap = True
                        break
                if not overlap:
                    selected.append(phrase)
                    if len(selected) >= 6:
                        break
            
            unique = selected if selected else unique[:6]
        else:
            unique = unique[:6]
        
        return unique
    
    @staticmethod
    def search_duckduckgo(phrase, max_results=5):
        """
        Поиск фразы через DuckDuckGo Search API.
        Возвращает список результатов с URL, заголовком и сниппетом.
        """
        if not DDGS_AVAILABLE:
            return []
        
        results = []
        try:
            with DDGS() as ddgs:
                # Ищем точную фразу в кавычках
                query = f'"{phrase}"'
                ddg_results = list(ddgs.text(
                    query,
                    region='ru-ru',
                    max_results=max_results
                ))
                
                # Если ничего не нашли по точной фразе, ищем без кавычек
                if not ddg_results:
                    ddg_results = list(ddgs.text(
                        phrase,
                        region='ru-ru',
                        max_results=max_results
                    ))
                
                for r in ddg_results:
                    url = r.get('href', '') or r.get('link', '')
                    if url and url.startswith('http'):
                        results.append({
                            'url': url,
                            'title': r.get('title', '')[:200],
                            'snippet': r.get('body', '')[:500],
                            'source': 'DuckDuckGo'
                        })
                        
        except Exception as e:
            pass
        
        return results[:max_results]
    
    @staticmethod
    def fetch_page_content(url, timeout=5):
        """
        Получение содержимого страницы для анализа совпадений.
        """
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept-Language': 'ru-RU,ru;q=0.9',
                'Accept': 'text/html,application/xhtml+xml',
            }
            r = requests.get(url, headers=headers, timeout=timeout, allow_redirects=True)
            if r.status_code == 200:
                soup = BeautifulSoup(r.text, 'html.parser')
                # Удаляем скрипты и стили
                for tag in soup(['script', 'style', 'nav', 'footer', 'header']):
                    tag.decompose()
                text = soup.get_text(separator=' ', strip=True)
                text = re.sub(r'\s+', ' ', text)
                return text[:2000]  # Ограничиваем длину
        except:
            pass
        return ''
    
    @staticmethod
    def calculate_match_percentage(phrase, snippet, title=''):
        """
        Вычисление процента совпадения фразы с найденным текстом.
        Использует несколько метрик.
        """
        if not snippet and not title:
            return 0
        
        # Объединяем сниппет и заголовок
        full_text = (snippet + ' ' + title).lower()
        phrase_lower = phrase.lower()
        
        # Метрика 1: Точное вхождение
        if phrase_lower in full_text:
            return 100.0
        
        # Метрика 2: Процент слов, найденных в тексте
        phrase_words = set(phrase_lower.split())
        text_words = set(full_text.split())
        
        if not phrase_words:
            return 0
        
        common_words = phrase_words & text_words
        recall = len(common_words) / len(phrase_words)
        
        # Метрика 3: Jaccard similarity
        jaccard = len(common_words) / len(phrase_words | text_words) if (phrase_words | text_words) else 0
        
        # Метрика 4: Совпадение последовательностей (2-граммы)
        phrase_bigrams = set(phrase_lower.split())
        text_bigrams = set(full_text.split())
        
        common_bigrams = phrase_bigrams & text_bigrams
        bigram_recall = len(common_bigrams) / len(phrase_bigrams) if phrase_bigrams else 0
        
        # Комбинированная метрика
        match_percentage = (
            recall * 0.4 +
            jaccard * 0.2 +
            bigram_recall * 0.4
        ) * 100
        
        return round(match_percentage, 1)
    
    @classmethod
    def check_plagiarism(cls, text):
        """
        Главный метод проверки на плагиат.
        Плагиат = максимальный процент совпадения с одним сайтом.
        Остальное = оригинальность.
        """
        text = AIDetector.clean_text(text)
        if not text or len(text) < 30:
            return {
                'plagiarism_percentage': 0,
                'matches': [],
                'error': 'Текст слишком короткий для проверки на плагиат'
            }
        
        # Извлекаем фразы
        phrases = cls.extract_phrases(text)
        
        if not phrases:
            return {
                'plagiarism_percentage': 0,
                'matches': [],
                'error': 'Не удалось извлечь фразы из текста'
            }
        
        # Ищем каждую фразу
        all_matches = []
        found_phrases = 0
        total_phrases = len(phrases)
        
        for i, phrase in enumerate(phrases):
            # Поиск через DuckDuckGo
            search_results = cls.search_duckduckgo(phrase)
            
            if search_results:
                found_phrases += 1
                for result in search_results:
                    match_percentage = cls.calculate_match_percentage(
                        phrase,
                        result.get('snippet', ''),
                        result.get('title', '')
                    )
                    
                    all_matches.append({
                        'phrase': phrase[:200],
                        'url': result.get('url', ''),
                        'title': result.get('title', '')[:200],
                        'snippet': result.get('snippet', '')[:500],
                        'match_percentage': match_percentage,
                        'source': result.get('source', 'DuckDuckGo')
                    })
            
            # Задержка между запросами
            if i < len(phrases) - 1:
                time.sleep(1.0 + random.random() * 0.5)
        
        # Удаляем дубликаты по URL
        seen_urls = set()
        unique_matches = []
        for match in all_matches:
            url = match['url']
            if url not in seen_urls:
                seen_urls.add(url)
                unique_matches.append(match)
        
        # Сортируем по проценту совпадения (от высокого к низкому)
        unique_matches.sort(key=lambda x: x['match_percentage'], reverse=True)
        
        # Берём топ-25 результатов
        unique_matches = unique_matches[:25]
        
        # Вычисляем процент плагиата = максимальный процент совпадения с ОДНИМ сайтом
        if unique_matches:
            # Группируем совпадения по URL и берём максимальный процент для каждого сайта
            site_max = {}
            for match in unique_matches:
                url = match['url']
                pct = match['match_percentage']
                if url not in site_max or pct > site_max[url]:
                    site_max[url] = pct
            
            # Плагиат = максимальный процент совпадения с одним сайтом
            plagiarism_percentage = max(site_max.values()) if site_max else 0
        else:
            plagiarism_percentage = 0
        
        plagiarism_percentage = min(plagiarism_percentage, 100.0)
        plagiarism_percentage = round(plagiarism_percentage, 1)
        
        return {
            'plagiarism_percentage': plagiarism_percentage,
            'matches': unique_matches,
            'phrases_checked': total_phrases,
            'phrases_found': found_phrases
        }


# ============================================================
# FLASK РОУТЫ
# ============================================================

@app.route('/')
def index():
    """Главная страница."""
    return render_template('index.html')

@app.route('/api/check', methods=['POST'])
def check_text():
    """
    API endpoint для проверки текста.
    """
    data = request.get_json()
    
    if not data or 'text' not in data:
        return jsonify({'error': 'Не передан текст для проверки'}), 400
    
    text = data['text'].strip()
    
    if not text:
        return jsonify({'error': 'Текст не может быть пустым'}), 400
    
    if len(text) < 20:
        return jsonify({'error': 'Текст слишком короткий (минимум 20 символов)'}), 400
    
    # Запускаем проверки
    ai_result = AIDetector.detect(text)
    plagiarism_result = PlagiarismDetector.check_plagiarism(text)
    
    # Формируем общий результат
    plagiarism_pct = plagiarism_result.get('plagiarism_percentage', 0)
    result = {
        'text_length': len(text),
        'ai_analysis': ai_result,
        'plagiarism_analysis': plagiarism_result,
        'overall_score': {
            'ai_probability': ai_result['ai_probability'],
            'plagiarism_percentage': plagiarism_pct,
            'originality_score': round(max(0, 100 - plagiarism_pct), 1)
        }
    }
    
    return jsonify(result)


@app.route('/api/health', methods=['GET'])
def health():
    """Проверка работоспособности сервера."""
    return jsonify({
        'status': 'ok',
        'web_scraping': WEB_SCRAPING_AVAILABLE,
        'duckduckgo_search': DDGS_AVAILABLE,
        'version': '1.0.0'
    })


# ============================================================
# ЗАПУСК
# ============================================================

if __name__ == '__main__':
    # Production: порт из переменной окружения PORT (Render), иначе 5000
    port = int(os.environ.get('PORT', 5000))
    # Production: debug выключен, host 0.0.0.0 для доступа извне
    debug = os.environ.get('FLASK_DEBUG', '0') == '1'
    host = os.environ.get('HOST', '0.0.0.0' if port != 5000 else '127.0.0.1')

    print("=" * 60)
    print("  Сервер проверки текста на плагиат и AI")
    print("=" * 60)
    print(f"  DuckDuckGo Search: {'Доступен' if DDGS_AVAILABLE else 'НЕ ДОСТУПЕН'}")
    print(f"  Веб-скрапинг:      {'Доступен' if WEB_SCRAPING_AVAILABLE else 'НЕ ДОСТУПЕН'}")
    print(f"  Режим:             {'Production' if not debug else 'Development'}")
    print(f"  Запуск:            http://{host}:{port}")
    print("=" * 60)
    app.run(debug=debug, host=host, port=port)