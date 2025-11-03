class VideoBuddyPopup {
  constructor() {
    this.currentVideoId = null;
    this.isConnected = false;
    this.chatHistory = [];
    this.init();
  }

  init() {
    this.setupEventListeners();
    this.checkBackendHealth();
    this.getVideoInfo();
    this.setupMessageListener();
  }

  setupEventListeners() {
    const sendButton = document.getElementById('sendButton');
    const messageInput = document.getElementById('messageInput');
    const historyButton = document.getElementById('historyButton');
    const clearButton = document.getElementById('clearButton');

    sendButton.addEventListener('click', () => this.sendMessage());
    messageInput.addEventListener('keypress', (e) => {
      if (e.key === 'Enter') {
        this.sendMessage();
      }
    });

    historyButton.addEventListener('click', () => this.showHistory());
    clearButton.addEventListener('click', () => this.clearChat());
  }

  setupMessageListener() {
    chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
      if (request.action === 'botResponse') {
        this.handleBotResponse(request);
      }
    });
  }

  async checkBackendHealth() {
    try {
      const response = await new Promise((resolve) => {
        chrome.runtime.sendMessage({ action: 'checkHealth' }, resolve);
      });

      this.isConnected = response.success && response.healthy;
      this.updateStatus();
    } catch (error) {
      this.isConnected = false;
      this.updateStatus();
    }
  }

  updateStatus() {
    const statusDot = document.getElementById('statusDot');
    const statusText = document.getElementById('statusText');

    if (this.isConnected) {
      statusDot.className = 'status-dot connected';
      statusText.textContent = 'Connected';
    } else {
      statusDot.className = 'status-dot disconnected';
      statusText.textContent = 'Disconnected';
    }
  }

  async getVideoInfo() {
    try {
      const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
      
      if (!tab.url.includes('youtube.com')) {
        this.showNoVideoMessage();
        return;
      }

      const response = await chrome.tabs.sendMessage(tab.id, { action: 'getVideoInfo' });
      
      if (response && response.hasVideo) {
        this.currentVideoId = response.videoId;
        this.updateVideoInfo(response);
      } else {
        this.showNoVideoMessage();
      }
    } catch (error) {
      console.error('Error getting video info:', error);
      this.showNoVideoMessage();
    }
  }

  updateVideoInfo(videoInfo) {
    const videoTitle = document.getElementById('videoTitle');
    const videoMeta = document.getElementById('videoMeta');

    videoTitle.textContent = videoInfo.videoTitle || 'Unknown Video';
    videoMeta.textContent = `${videoInfo.platform || 'YouTube'} • Video ID: ${videoInfo.videoId}`;
  }

  showNoVideoMessage() {
    const videoTitle = document.getElementById('videoTitle');
    const videoMeta = document.getElementById('videoMeta');

    videoTitle.textContent = 'No video detected';
    videoMeta.textContent = 'Navigate to a YouTube video to start chatting';
  }

  async sendMessage() {
    const messageInput = document.getElementById('messageInput');
    const message = messageInput.value.trim();

    if (!message) return;

    if (!this.currentVideoId) {
      this.addMessage('error', 'Please navigate to a YouTube video first.');
      return;
    }

    if (!this.isConnected) {
      this.addMessage('error', 'Backend server is not connected. Please make sure it\'s running.');
      return;
    }

    // Add user message to chat
    this.addMessage('user', message);
    messageInput.value = '';

    // Show typing indicator
    this.showTypingIndicator();

    // Send message to content script
    try {
      const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
      chrome.tabs.sendMessage(tab.id, {
        action: 'sendMessage',
        message: message
      });
    } catch (error) {
      console.error('Error sending message:', error);
      this.hideTypingIndicator();
      this.addMessage('error', 'Failed to send message. Please try again.');
    }
  }

  handleBotResponse(request) {
    this.hideTypingIndicator();
    
    if (request.success) {
      this.addMessage('bot', request.message);
    } else {
      this.addMessage('error', request.message);
    }
  }

  addMessage(type, text) {
    const chatMessages = document.getElementById('chatMessages');
    
    // Remove welcome message if it exists
    const welcomeMessage = chatMessages.querySelector('.welcome-message');
    if (welcomeMessage) {
      welcomeMessage.remove();
    }

    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${type}`;
    
    const bubbleDiv = document.createElement('div');
    bubbleDiv.className = 'message-bubble';
    bubbleDiv.textContent = text;
    
    messageDiv.appendChild(bubbleDiv);
    chatMessages.appendChild(messageDiv);
    
    // Scroll to bottom
    chatMessages.scrollTop = chatMessages.scrollHeight;
  }

  showTypingIndicator() {
    const chatMessages = document.getElementById('chatMessages');
    
    const typingDiv = document.createElement('div');
    typingDiv.className = 'message bot typing-message';
    typingDiv.innerHTML = `
      <div class="typing-indicator">
        <div class="typing-dot"></div>
        <div class="typing-dot"></div>
        <div class="typing-dot"></div>
      </div>
    `;
    
    chatMessages.appendChild(typingDiv);
    chatMessages.scrollTop = chatMessages.scrollHeight;
  }

  hideTypingIndicator() {
    const typingMessage = document.querySelector('.typing-message');
    if (typingMessage) {
      typingMessage.remove();
    }
  }

  async showHistory() {
    if (!this.currentVideoId) {
      this.addMessage('error', 'No video selected for history.');
      return;
    }

    try {
      const response = await new Promise((resolve) => {
        chrome.runtime.sendMessage({
          action: 'getChatHistory',
          videoId: this.currentVideoId
        }, resolve);
      });

      if (response.success && response.data.messages) {
        this.displayHistory(response.data.messages);
      } else {
        this.addMessage('bot', 'No chat history found for this video.');
      }
    } catch (error) {
      console.error('Error fetching history:', error);
      this.addMessage('error', 'Failed to fetch chat history.');
    }
  }

  displayHistory(messages) {
    const chatMessages = document.getElementById('chatMessages');
    
    // Clear current messages
    chatMessages.innerHTML = '';
    
    if (messages.length === 0) {
      this.addMessage('bot', 'No previous conversations found.');
      return;
    }

    // Add history header
    const historyHeader = document.createElement('div');
    historyHeader.className = 'welcome-message';
    historyHeader.innerHTML = '<p>📋 Chat History</p>';
    chatMessages.appendChild(historyHeader);

    // Add messages from history
    messages.reverse().forEach(msg => {
      this.addMessage('user', msg.question);
      this.addMessage('bot', msg.response);
    });
  }

  clearChat() {
    const chatMessages = document.getElementById('chatMessages');
    chatMessages.innerHTML = `
      <div class="welcome-message">
        <p>👋 Welcome to VideoBuddy!</p>
        <p>Ask me anything about the current video.</p>
      </div>
    `;
  }
}

// Initialize popup when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
  new VideoBuddyPopup();
});