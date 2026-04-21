#!/usr/bin/env python3
"""
Bot Manager - Flask Backend
Main application file for managing DeepSeek AI bots
"""

import os
import json
import time
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any

from flask import Flask, render_template, request, jsonify, send_file
from flask_cors import CORS
import requests
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize Flask app
app = Flask(__name__)
CORS(app)

# Configuration
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Paths
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / 'data'
BOTS_FILE = DATA_DIR / 'bots.json'
CHATS_DIR = DATA_DIR / 'chats'

# Ensure directories exist
DATA_DIR.mkdir(exist_ok=True)
CHATS_DIR.mkdir(exist_ok=True)

# Initialize bots file if it doesn't exist
if not BOTS_FILE.exists():
    with open(BOTS_FILE, 'w') as f:
        json.dump([], f)

# DeepSeek API configuration
DEEPSEEK_API_URL = "https://api.deepseek.com/v1/chat/completions"
DEEPSEEK_MODEL = "deepseek-chat"
DEEPSEEK_API_KEY = os.environ.get('DEEPSEEK_API_KEY')

# GitHub API configuration
GITHUB_API_URL = "https://api.github.com"
GITHUB_TOKEN = os.environ.get('GITHUB_TOKEN')

class BotManager:
    """Manages bot operations and data persistence"""
    
    @staticmethod
    def load_bots() -> List[Dict]:
        """Load all bots from JSON file"""
        try:
            with open(BOTS_FILE, 'r') as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            return []
    
    @staticmethod
    def save_bots(bots: List[Dict]) -> None:
        """Save bots to JSON file"""
        with open(BOTS_FILE, 'w') as f:
            json.dump(bots, f, indent=2)
    
    @staticmethod
    def get_bot(bot_id: str) -> Optional[Dict]:
        """Get a specific bot by ID"""
        bots = BotManager.load_bots()
        for bot in bots:
            if bot['id'] == bot_id:
                return bot
        return None
    
    @staticmethod
    def create_bot(bot_data: Dict) -> Dict:
        """Create a new bot"""
        bots = BotManager.load_bots()
        
        bot_id = str(uuid.uuid4())
        bot = {
            'id': bot_id,
            'name': bot_data['name'],
            'system_prompt': bot_data.get('system_prompt', 'You are a helpful AI assistant.'),
            'temperature': float(bot_data.get('temperature', 0.7)),
            'max_tokens': int(bot_data.get('max_tokens', 2048)),
            'provider': 'DeepSeek',
            'model': DEEPSEEK_MODEL,
            'is_active': True,
            'created_at': datetime.now().isoformat(),
            'updated_at': datetime.now().isoformat(),
            'message_count': 0,
            'token_count': 0
        }
        
        bots.append(bot)
        BotManager.save_bots(bots)
        
        # Create chat directory for this bot
        bot_chat_dir = CHATS_DIR / bot_id
        bot_chat_dir.mkdir(exist_ok=True)
        
        return bot
    
    @staticmethod
    def update_bot(bot_id: str, update_data: Dict) -> Optional[Dict]:
        """Update an existing bot"""
        bots = BotManager.load_bots()
        
        for i, bot in enumerate(bots):
            if bot['id'] == bot_id:
                # Update allowed fields
                if 'name' in update_data:
                    bots[i]['name'] = update_data['name']
                if 'system_prompt' in update_data:
                    bots[i]['system_prompt'] = update_data['system_prompt']
                if 'temperature' in update_data:
                    bots[i]['temperature'] = float(update_data['temperature'])
                if 'max_tokens' in update_data:
                    bots[i]['max_tokens'] = int(update_data['max_tokens'])
                if 'is_active' in update_data:
                    bots[i]['is_active'] = bool(update_data['is_active'])
                
                bots[i]['updated_at'] = datetime.now().isoformat()
                BotManager.save_bots(bots)
                return bots[i]
        
        return None
    
    @staticmethod
    def delete_bot(bot_id: str) -> bool:
        """Delete a bot and its chat history"""
        bots = BotManager.load_bots()
        
        # Remove bot from list
        new_bots = [bot for bot in bots if bot['id'] != bot_id]
        
        if len(new_bots) != len(bots):
            BotManager.save_bots(new_bots)
            
            # Delete chat directory
            bot_chat_dir = CHATS_DIR / bot_id
            if bot_chat_dir.exists():
                import shutil
                shutil.rmtree(bot_chat_dir)
            
            return True
        
        return False
    
    @staticmethod
    def save_chat(bot_id: str, messages: List[Dict]) -> str:
        """Save chat conversation to file"""
        chat_id = datetime.now().strftime('%Y%m%d_%H%M%S')
        chat_file = CHATS_DIR / bot_id / f"{chat_id}.json"
        
        chat_data = {
            'id': chat_id,
            'bot_id': bot_id,
            'timestamp': datetime.now().isoformat(),
            'messages': messages
        }
        
        with open(chat_file, 'w') as f:
            json.dump(chat_data, f, indent=2)
        
        return chat_id
    
    @staticmethod
    def load_chat_history(bot_id: str, limit: int = 50) -> List[Dict]:
        """Load chat history for a bot"""
        bot_chat_dir = CHATS_DIR / bot_id
        
        if not bot_chat_dir.exists():
            return []
        
        chats = []
        for chat_file in sorted(bot_chat_dir.glob('*.json'), reverse=True)[:limit]:
            try:
                with open(chat_file, 'r') as f:
                    chat_data = json.load(f)
                    chats.append(chat_data)
            except (json.JSONDecodeError, FileNotFoundError):
                continue
        
        return chats
    
    @staticmethod
    def clear_chat_history(bot_id: str) -> bool:
        """Clear all chat history for a bot"""
        bot_chat_dir = CHATS_DIR / bot_id
        
        if bot_chat_dir.exists():
            import shutil
            shutil.rmtree(bot_chat_dir)
            bot_chat_dir.mkdir(exist_ok=True)
            return True
        
        return False
    
    @staticmethod
    def get_analytics() -> Dict:
        """Get usage analytics"""
        bots = BotManager.load_bots()
        
        total_bots = len(bots)
        active_bots = sum(1 for bot in bots if bot.get('is_active', False))
        
        # Calculate messages and tokens
        total_messages = sum(bot.get('message_count', 0) for bot in bots)
        total_tokens = sum(bot.get('token_count', 0) for bot in bots)
        
        # Get messages per day for last 7 days
        messages_per_day = []
        for i in range(6, -1, -1):
            date = (datetime.now() - timedelta(days=i)).strftime('%Y-%m-%d')
            day_count = 0
            
            for bot in bots:
                bot_chat_dir = CHATS_DIR / bot['id']
                if bot_chat_dir.exists():
                    for chat_file in bot_chat_dir.glob('*.json'):
                        if date in chat_file.stem:
                            try:
                                with open(chat_file, 'r') as f:
                                    chat_data = json.load(f)
                                    day_count += len(chat_data.get('messages', []))
                            except:
                                continue
            
            messages_per_day.append({
                'date': date,
                'count': day_count
            })
        
        # Token usage by bot
        token_usage = []
        for bot in bots:
            if bot.get('token_count', 0) > 0:
                token_usage.append({
                    'bot_name': bot['name'],
                    'tokens': bot['token_count']
                })
        
        return {
            'total_bots': total_bots,
            'active_bots': active_bots,
            'total_messages': total_messages,
            'total_tokens': total_tokens,
            'messages_per_day': messages_per_day,
            'token_usage': token_usage
        }
    
    @staticmethod
    def update_bot_stats(bot_id: str, message_count: int = 1, token_count: int = 0) -> None:
        """Update bot statistics"""
        bots = BotManager.load_bots()
        
        for i, bot in enumerate(bots):
            if bot['id'] == bot_id:
                bots[i]['message_count'] = bot.get('message_count', 0) + message_count
                bots[i]['token_count'] = bot.get('token_count', 0) + token_count
                bots[i]['updated_at'] = datetime.now().isoformat()
                break
        
        BotManager.save_bots(bots)

class DeepSeekAPI:
    """Handles communication with DeepSeek API"""
    
    @staticmethod
    def chat_completion(bot: Dict, messages: List[Dict], max_retries: int = 3) -> Dict:
        """Send chat completion request to DeepSeek API"""
        
        if not DEEPSEEK_API_KEY:
            raise ValueError("DeepSeek API key not configured")
        
        headers = {
            'Authorization': f'Bearer {DEEPSEEK_API_KEY}',
            'Content-Type': 'application/json'
        }
        
        # Prepare messages with system prompt
        api_messages = []
        
        # Add system message if bot has system prompt
        if bot.get('system_prompt'):
            api_messages.append({
                'role': 'system',
                'content': bot['system_prompt']
            })
        
        # Add conversation history
        api_messages.extend(messages)
        
        payload = {
            'model': DEEPSEEK_MODEL,
            'messages': api_messages,
            'temperature': bot.get('temperature', 0.7),
            'max_tokens': bot.get('max_tokens', 2048),
            'stream': False
        }
        
        # Retry logic
        for attempt in range(max_retries):
            try:
                start_time = time.time()
                response = requests.post(
                    DEEPSEEK_API_URL,
                    headers=headers,
                    json=payload,
                    timeout=30
                )
                response_time = time.time() - start_time
                
                if response.status_code == 200:
                    data = response.json()
                    
                    # Extract response
                    if 'choices' in data and len(data['choices']) > 0:
                        message = data['choices'][0]['message']
                        usage = data.get('usage', {})
                        
                        return {
                            'success': True,
                            'message': message['content'],
                            'tokens': {
                                'prompt': usage.get('prompt_tokens', 0),
                                'completion': usage.get('completion_tokens', 0),
                                'total': usage.get('total_tokens', 0)
                            },
                            'response_time': response_time
                        }
                    else:
                        raise ValueError("No choices in API response")
                
                elif response.status_code == 429:
                    # Rate limit
                    if attempt < max_retries - 1:
                        time.sleep(2 ** attempt)  # Exponential backoff
                        continue
                    else:
                        return {
                            'success': False,
                            'error': 'Rate limit exceeded. Please try again later.'
                        }
                
                elif response.status_code == 401:
                    return {
                        'success': False,
                        'error': 'Invalid API key. Please check your settings.'
                    }
                
                else:
                    error_msg = f"API error: {response.status_code}"
                    try:
                        error_data = response.json()
                        if 'error' in error_data:
                            error_msg = error_data['error'].get('message', error_msg)
                    except:
                        pass
                    
                    return {
                        'success': False,
                        'error': error_msg
                    }
            
            except requests.exceptions.Timeout:
                if attempt < max_retries - 1:
                    continue
                return {
                    'success': False,
                    'error': 'Request timeout. Please try again.'
                }
            
            except requests.exceptions.ConnectionError:
                if attempt < max_retries - 1:
                    time.sleep(1)
                    continue
                return {
                    'success': False,
                    'error': 'Connection error. Please check your internet connection.'
                }
            
            except Exception as e:
                return {
                    'success': False,
                    'error': f'Unexpected error: {str(e)}'
                }
        
        return {
            'success': False,
            'error': 'Max retries exceeded. Please try again.'
        }

class GitHubManager:
    """Handles GitHub operations"""
    
    @staticmethod
    def push_to_github(repo_name: str, github_token: str) -> Dict