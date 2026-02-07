import os
import logging
import sqlite3
import json
from pathlib import Path
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, MessageHandler, 
    CallbackQueryHandler, ContextTypes, filters
)

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Bot configuration
BOT_TOKEN = "7899959283:AAEmCJ1XeZQxATUVrZYzUUYVBYtU7gNxvwU"
ADMIN_ID = 5727367215  # Your Telegram user ID

# Database connection function
def get_db():
    conn = sqlite3.connect('music_bot.db')
    return conn

# Initialize database (simplified)
def init_db():
    conn = get_db()
    c = conn.cursor()
    
    # Create tables if they don't exist
    c.execute('''CREATE TABLE IF NOT EXISTS music
                 (id INTEGER PRIMARY KEY, 
                  file_id TEXT, 
                  title TEXT, 
                  artist TEXT,
                  category TEXT,
                  play_count INTEGER DEFAULT 0)''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS playlists
                 (id INTEGER PRIMARY KEY,
                  user_id INTEGER,
                  name TEXT,
                  created_at DATETIME DEFAULT CURRENT_TIMESTAMP)''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS playlist_songs
                 (playlist_id INTEGER,
                  song_id INTEGER,
                  added_at DATETIME DEFAULT CURRENT_TIMESTAMP)''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS user_preferences
                 (user_id INTEGER PRIMARY KEY,
                  liked_songs TEXT)''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS listening_history
                 (id INTEGER PRIMARY KEY,
                  user_id INTEGER,
                  song_id INTEGER,
                  listened_at DATETIME DEFAULT CURRENT_TIMESTAMP)''')
    
    conn.commit()
    conn.close()

# Initialize database
init_db()

# ========== START COMMAND ==========

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start command."""
    user = update.effective_user
    welcome_text = f"""🎵 *Welcome {user.first_name}!*

✨ *Features:*
• 🎶 Listen to music
• 📋 Create playlists
• ❤️ Like songs
• 🎯 Get recommendations

Use /menu to see all options!"""
    
    keyboard = [
        [InlineKeyboardButton("🎵 Browse Music", callback_data='browse_music'),
         InlineKeyboardButton("🔍 Search", callback_data='search_music')],
        [InlineKeyboardButton("📋 My Playlists", callback_data='my_playlists'),
         InlineKeyboardButton("👤 My Profile", callback_data='my_profile')],
        [InlineKeyboardButton("💬 Chat with Admin", callback_data='start_chat')]
    ]
    
    await update.message.reply_text(
        welcome_text, 
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

# ========== ADD MUSIC COMMAND ==========

async def add_music(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Add music to database."""
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("❌ Admin only command.")
        return
    
    if len(context.args) < 3:
        await update.message.reply_text(
            "Usage: /addmusic \"Title\" \"Artist\" \"Category\"\n"
            "Then send the audio file."
        )
        return
    
    title = context.args[0]
    artist = context.args[1]
    category = context.args[2]
    
    # Store info temporarily
    context.user_data['new_music'] = {
        'title': title,
        'artist': artist,
        'category': category
    }
    
    await update.message.reply_text(
        f"Now send me the audio file for:\n"
        f"🎵 {title} - {artist}\n"
        f"📁 Category: {category}"
    )

async def handle_audio(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle audio files."""
    if update.effective_user.id != ADMIN_ID:
        return
    
    if 'new_music' in context.user_data:
        audio = update.message.audio
        if audio:
            file_id = audio.file_id
            music_info = context.user_data['new_music']
            
            # Save to database
            conn = get_db()
            c = conn.cursor()
            c.execute(
                "INSERT INTO music (file_id, title, artist, category) VALUES (?, ?, ?, ?)",
                (file_id, music_info['title'], music_info['artist'], music_info['category'])
            )
            conn.commit()
            conn.close()
            
            await update.message.reply_text(
                f"✅ Music added!\n"
                f"Title: {music_info['title']}\n"
                f"Artist: {music_info['artist']}\n"
                f"Category: {music_info['category']}"
            )
            
            del context.user_data['new_music']

# ========== PLAY MUSIC ==========

async def play_song(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Play a song."""
    query = update.callback_query
    await query.answer()
    
    song_id = int(query.data.replace('play_', ''))
    
    # Store last played song
    context.user_data['last_song_id'] = song_id
    
    # Get song from database
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT file_id, title, artist FROM music WHERE id=?", (song_id,))
    result = c.fetchone()
    conn.close()
    
    if result:
        file_id, title, artist = result
        
        # Add to history
        conn = get_db()
        c = conn.cursor()
        c.execute(
            "INSERT INTO listening_history (user_id, song_id) VALUES (?, ?)",
            (update.effective_user.id, song_id)
        )
        c.execute(
            "UPDATE music SET play_count = play_count + 1 WHERE id = ?",
            (song_id,)
        )
        conn.commit()
        conn.close()
        
        caption = f"🎵 *Now Playing:*\n{title} - {artist}"
        
        # Send audio
        await context.bot.send_audio(
            chat_id=query.message.chat_id,
            audio=file_id,
            caption=caption,
            parse_mode='Markdown'
        )
    else:
        await query.message.reply_text("Song not found!")

# ========== MAIN FUNCTION ==========

def main():
    """Start the bot."""
    application = Application.builder().token(BOT_TOKEN).build()
    
    # Command handlers
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("addmusic", add_music))
    
    # Message handlers
    application.add_handler(MessageHandler(filters.AUDIO, handle_audio))
    
    # Callback query handler
    application.add_handler(CallbackQueryHandler(play_song, pattern='^play_'))
    
    # Start bot
    print("🤖 Music Bot is starting...")
    print("📱 Bot is running. Press Ctrl+C to stop.")
    
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()