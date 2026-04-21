# README.md

# 🤖 Bot Manager - DeepSeek AI Assistant Platform

A complete web-based application for managing and interacting with AI bots powered exclusively by DeepSeek V3.2 API.

![Bot Manager Screenshot](https://via.placeholder.com/800x450/1a1a2e/ffffff?text=Bot+Manager+Dashboard)

## ✨ Features

### 🤖 Bot Management
- Create, edit, and delete AI bots
- Customize system prompts for each bot
- Configure temperature and max tokens
- Toggle bot active/inactive status
- Search and filter bots by name

### 💬 Intelligent Chat Interface
- Real-time conversations with selected bots
- Message history persistence
- Token usage tracking
- Response time monitoring
- Export conversations as text files

### 📊 Analytics Dashboard
- Visual charts for message statistics
- Token usage breakdown by bot
- Daily activity tracking
- Performance metrics

### ⚙️ Settings & Configuration
- DeepSeek API key management
- Model parameter configuration
- Theme switching (light/dark mode)
- Data export/import functionality
- GitHub integration for backup

### 🔗 GitHub Integration
- Push all bot data to GitHub repositories
- Create new repositories automatically
- Secure token storage
- One-click backup solution

## 🚀 Quick Start

### Prerequisites
- Python 3.8 or higher
- DeepSeek API key (get from [DeepSeek Platform](https://platform.deepseek.com/))

### Installation

1. **Clone the repository:**
git clone https://github.com/yourusername/bot-manager.git
cd bot-manager

2. **Install dependencies:**
pip install -r requirements.txt

3. **Set up environment variables:**
Create a `.env` file in the root directory:
DEEPSEEK_API_KEY=your_api_key_here
FLASK_SECRET_KEY=your_secret_key_here

4. **Create necessary directories:**
mkdir -p data/chats

5. **Run the application:**
python app.py

6. **Open your browser:**
Navigate to `http://localhost:5000`

## 📁 Project Structure

bot-manager/
├── app.py                 # Flask backend server
├── requirements.txt