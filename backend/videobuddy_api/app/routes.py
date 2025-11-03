
from flask import Blueprint, request, jsonify
from .services import VideoService, ChatService,LLMModelService
from .models import db
from datetime import datetime
import random

api = Blueprint('api', __name__)

@api.route('/ask', methods=['POST'])
def ask_question():
    """POST endpoint for asking questions about videos"""
    try:
        data = request.get_json()
        
        # Validate required fields
        video_id = data.get('video_id')
        if not video_id:
            return jsonify({'error': 'No video ID provided'}), 400
        
        question = data.get('question')
        if not question:
            return jsonify({'error': 'No question provided'}), 400
        
        timestamp = data.get('timestamp', 0.0)
        platform = data.get('platform', 'youtube')
        video_title = data.get('title', f"Video {video_id}")
        
        # Create or get video record
        video = VideoService.create_or_get_video(video_id, title=video_title, platform=platform)

        # Generate response
        response = LLMModelService.get_model_response(video_id=video_id, question=question)

        # Save chat message to database
        chat_message = ChatService.save_chat_message(
            video_id=video_id,
            question=question,
            response=response,
            video_timestamp=timestamp
        )
        
        return jsonify({
            'response': response,
            'video_id': video_id,
            'timestamp': timestamp,
            'message_id': chat_message.id,
            'success': True
        })
        
    except Exception as e:
        return jsonify({'error': f'Server error: {str(e)}'}), 500

@api.route('/history/<video_id>', methods=['GET'])
def get_chat_history(video_id):
    """GET endpoint for retrieving chat history for a specific video"""
    try:
        limit = request.args.get('limit', 50, type=int)
        
        # Get chat history from database
        messages = ChatService.get_chat_history(video_id, limit=limit)
        
        # Get video info
        video = VideoService.get_video_by_id(video_id)
        
        return jsonify({
            'video_id': video_id,
            'video_info': video.to_dict() if video else None,
            'messages': [msg.to_dict() for msg in messages],
            'count': len(messages),
            'success': True
        })
        
    except Exception as e:
        return jsonify({'error': f'Server error: {str(e)}'}), 500

@api.route('/videos', methods=['GET'])
def get_all_videos():
    """GET endpoint for retrieving all videos with chat history"""
    try:
        videos = VideoService.get_all_videos()
        
        return jsonify({
            'videos': [video.to_dict() for video in videos],
            'count': len(videos),
            'success': True
        })
        
    except Exception as e:
        return jsonify({'error': f'Server error: {str(e)}'}), 500

@api.route('/history/<video_id>', methods=['DELETE'])
def clear_chat_history(video_id):
    """DELETE endpoint for clearing chat history for a specific video"""
    try:
        deleted_count = ChatService.clear_chat_history(video_id)
        
        return jsonify({
            'message': f'Deleted {deleted_count} chat messages for video {video_id}',
            'deleted_count': deleted_count,
            'success': True
        })
        
    except Exception as e:
        return jsonify({'error': f'Server error: {str(e)}'}), 500

@api.route('/stats', methods=['GET'])
def get_stats():
    """GET endpoint for retrieving API statistics"""
    try:
        from .models import Video, ChatMessage
        
        total_videos = Video.query.count()
        total_messages = ChatMessage.query.count()
        
        return jsonify({
            'stats': {
                'total_videos': total_videos,
                'total_messages': total_messages
            },
            'success': True
        })
        
    except Exception as e:
        return jsonify({'error': f'Server error: {str(e)}'}), 500

@api.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'message': 'VideoBuddy Chat API is running',
        'timestamp': datetime.utcnow().isoformat(),
        'database': 'connected'
    })
