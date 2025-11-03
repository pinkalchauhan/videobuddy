import pandas as pd
import os
import re
import glob
from googletrans import Translator
from deep_translator import GoogleTranslator
from langdetect import detect, DetectorFactory
import time
import numpy as np
from concurrent.futures import ThreadPoolExecutor
import logging
import re
from googletrans import Translator
import time
from typing import Optional, List



# def detect_language(text, max_length=500):
#     """
#     Detect the language of the text by sampling from the content.
#     Uses up to `max_length` characters of meaningful text for detection.
#     """
#     try:
#         if not text or len(text.strip()) < 3:
#             return False  # Too short to detect language

#         # Clean and condense whitespace
#         text = re.sub(r'\s+', ' ', text).strip()

#         # Use only the first `max_length` characters
#         sample = text[:max_length]

#         lang = detect(sample)
#         return lang

#     except Exception:
#         return False

def translate_text(text: str, source_lang: str, target_lang: str = 'en') -> str:
    """
    Translate YouTube transcript text from source language to target language.
    
    Args:
        text (str): The transcript text to translate
        source_lang (str): Source language code (e.g., 'es', 'fr', 'de')
        target_lang (str): Target language code (default: 'en')
    
    Returns:
        str: Translated text
    """
    
    # Initialize translator
    translator = Translator()
    
    # Clean the text - remove excessive whitespace and transcript artifacts
    text = re.sub(r'\s+', ' ', text.strip())
    text = re.sub(r'\[.*?\]', '', text)  # Remove [Music], [Applause], etc.
    text = re.sub(r'\(.*?\)', '', text)  # Remove (inaudible), etc.
    
    # If text is empty after cleaning
    if not text:
        return ""
    
    # Google Translate has a character limit (~5000 chars per request)
    # Split long text into chunks
    max_chunk_size = 4000
    
    if len(text) <= max_chunk_size:
        try:
            result = translator.translate(text, src=source_lang, dest=target_lang)
            return result.text
        except Exception as e:
            print(f"Translation error: {e}")
            return text
    
    # For longer texts, split into chunks
    chunks = split_text_into_chunks(text, max_chunk_size)
    translated_chunks = []
    
    for i, chunk in enumerate(chunks):
        try:
            # Add small delay to avoid rate limiting
            if i > 0:
                time.sleep(0.1)
            
            result = translator.translate(chunk, src=source_lang, dest=target_lang)
            translated_chunks.append(result.text)
            
        except Exception as e:
            print(f"Error translating chunk {i+1}: {e}")
            translated_chunks.append(chunk)  # Keep original if translation fails
    
    return ' '.join(translated_chunks)

def split_text_into_chunks(text: str, max_size: int) -> List[str]:
    """
    Split text into chunks while preserving sentence boundaries.
    
    Args:
        text (str): Text to split
        max_size (int): Maximum chunk size in characters
    
    Returns:
        List[str]: List of text chunks
    """
    if len(text) <= max_size:
        return [text]
    
    chunks = []
    current_chunk = ""
    
    # Split by sentences first
    sentences = re.split(r'(?<=[.!?])\s+', text)
    
    for sentence in sentences:
        # If single sentence is too long, split by words
        if len(sentence) > max_size:
            words = sentence.split()
            for word in words:
                if len(current_chunk) + len(word) + 1 <= max_size:
                    current_chunk += (" " + word) if current_chunk else word
                else:
                    if current_chunk:
                        chunks.append(current_chunk.strip())
                    current_chunk = word
        else:
            # Check if adding this sentence exceeds limit
            if len(current_chunk) + len(sentence) + 1 <= max_size:
                current_chunk += (" " + sentence) if current_chunk else sentence
            else:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                current_chunk = sentence
    
    # Add the last chunk
    if current_chunk:
        chunks.append(current_chunk.strip())
    
    return chunks
