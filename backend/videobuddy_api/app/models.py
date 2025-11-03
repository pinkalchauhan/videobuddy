from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class Video(db.Model):
    __tablename__ = 'videos'
    
    id = db.Column(db.Integer, primary_key=True)
    video_id = db.Column(db.String(50), unique=True, nullable=False)
    title = db.Column(db.String(200))
    platform = db.Column(db.String(20), default='youtube')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationship with chat messages
    chat_messages = db.relationship('ChatMessage', backref='video', lazy=True, cascade='all, delete-orphan')
    
    def to_dict(self):
        return {
            'id': self.id,
            'video_id': self.video_id,
            'title': self.title,
            'platform': self.platform,
            'created_at': self.created_at.isoformat(),
            'message_count': len(self.chat_messages)
        }

class ChatMessage(db.Model):
    __tablename__ = 'chat_messages'
    
    id = db.Column(db.Integer, primary_key=True)
    video_id = db.Column(db.String(50), db.ForeignKey('videos.video_id'), nullable=False)
    question = db.Column(db.Text, nullable=False)
    response = db.Column(db.Text, nullable=False)
    video_timestamp = db.Column(db.Float, default=0.0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'video_id': self.video_id,
            'question': self.question,
            'response': self.response,
            'video_timestamp': self.video_timestamp,
            'created_at': self.created_at.isoformat()
        }