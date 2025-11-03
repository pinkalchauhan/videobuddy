// filepath: /home/bacancy/Development/DataScience/DL/VideoBuddy/frontend/background/background.js
class APIManager {
  constructor() {
    this.baseURL = 'http://127.0.0.1:5000/api';
    this.apiKey = null;
  }

  async sendChatRequest(message, videoId, timestamp, platform = 'youtube') {
    const payload = {
      question: message,
      video_id: videoId,
      timestamp: timestamp,
      platform: platform
    };

    try {
      console.log('Sending request to backend:', payload);
      
      const response = await fetch(`${this.baseURL}/ask`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...(this.apiKey && { 'Authorization': `Bearer ${this.apiKey}` })
        },
        body: JSON.stringify(payload)
      });
      
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }
      
      const result = await response.json();
      console.log('Backend response:', result);
      return result;
    } catch (error) {
      console.error('API request failed:', error);
      throw error;
    }
  }

  async getChatHistory(videoId) {
    try {
      const response = await fetch(`${this.baseURL}/history/${videoId}`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
          ...(this.apiKey && { 'Authorization': `Bearer ${this.apiKey}` })
        }
      });
      
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }
      
      return await response.json();
    } catch (error) {
      console.error('Failed to get chat history:', error);
      throw error;
    }
  }

  async checkHealth() {
    try {
      const response = await fetch(`${this.baseURL}/health`);
      return response.ok;
    } catch (error) {
      console.error('Health check failed:', error);
      return false;
    }
  }
}

// Initialize API manager
const apiManager = new APIManager();

// Message handler for communication between popup and content script
chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
  console.log('Background received message:', request);

  if (request.action === 'sendToBackend') {
    handleBackendCommunication(request, sender);
  } else if (request.action === 'getChatHistory') {
    handleGetChatHistory(request, sendResponse);
  } else if (request.action === 'checkHealth') {
    handleHealthCheck(sendResponse);
  }
  
  // Return true to indicate we'll send a response asynchronously
  return true;
});

async function handleBackendCommunication(request, sender) {
  try {
    console.log('Sending to backend:', request);
    
    const response = await apiManager.sendChatRequest(
      request.message,
      request.videoId,
      request.timestamp,
      request.platform
    );
    
    // Send response back to content script
    chrome.tabs.sendMessage(sender.tab.id, {
      action: 'botResponse',
      message: response.response || 'Sorry, I couldn\'t process that.',
      success: true,
      data: response
    });
    
    // Also send to popup if it's open
    chrome.runtime.sendMessage({
      action: 'botResponse',
      message: response.response,
      success: true,
      data: response
    });
    
  } catch (error) {
    console.error('Backend communication failed:', error);
    
    const errorMessage = 'Sorry, there was an error connecting to the chat service. Please make sure the backend server is running.';
    
    // Send error to content script
    chrome.tabs.sendMessage(sender.tab.id, {
      action: 'botResponse',
      message: errorMessage,
      success: false,
      error: error.message
    });
    
    // Also send to popup if it's open
    chrome.runtime.sendMessage({
      action: 'botResponse',
      message: errorMessage,
      success: false,
      error: error.message
    });
  }
}

async function handleGetChatHistory(request, sendResponse) {
  try {
    const history = await apiManager.getChatHistory(request.videoId);
    sendResponse({ success: true, data: history });
  } catch (error) {
    sendResponse({ success: false, error: error.message });
  }
}

async function handleHealthCheck(sendResponse) {
  try {
    const isHealthy = await apiManager.checkHealth();
    sendResponse({ success: true, healthy: isHealthy });
  } catch (error) {
    sendResponse({ success: false, healthy: false, error: error.message });
  }
}

// Handle extension installation
chrome.runtime.onInstalled.addListener(() => {
  console.log('VideoBuddy extension installed');
});