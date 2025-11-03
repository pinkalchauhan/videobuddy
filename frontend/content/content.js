class VideoDetector {
  constructor() {
    this.currentVideo = null;
    this.videoInfo = null;
    this.init();
  }

  init() {
    console.log('VideoDetector initialized on:', window.location.href);
    
    // Wait for page to load completely
    if (document.readyState === 'loading') {
      document.addEventListener('DOMContentLoaded', () => {
        setTimeout(() => this.detectVideo(), 1000);
      });
    } else {
      setTimeout(() => this.detectVideo(), 1000);
    }
    
    this.setupVideoListeners();
    this.setupURLChangeListener();
  }

  detectVideo() {
    console.log('Detecting video...');
    
    // Find video element
    const videos = document.querySelectorAll('video');
    if (videos.length > 0) {
      this.currentVideo = videos[0];
      console.log('Video element found:', this.currentVideo);
    } else {
      console.log('No video element found');
    }
    
    // Extract video info regardless of video element
    this.extractVideoInfo();
  }

  extractVideoInfo() {
    console.log('Extracting video info from URL:', window.location.href);
    
    let videoId = null;
    let title = 'Unknown Video';
    let currentTime = 0;

    // Always try to extract video ID from URL first
    videoId = this.extractYouTubeVideoId(window.location.href);
    console.log('Extracted video ID:', videoId);

    // Get current time if video element exists
    if (this.currentVideo) {
      currentTime = this.currentVideo.currentTime || 0;
      console.log('Current video time:', currentTime);
    }

    // Try to get video title from multiple selectors
    const titleSelectors = [
      'h1.ytd-video-primary-info-renderer',
      'h1.ytd-watch-metadata',
      '#title h1',
      '.ytd-video-primary-info-renderer h1',
      'h1 yt-formatted-string',
      'h1[class*="title"]',
      '.watch-main-col h1'
    ];

    for (const selector of titleSelectors) {
      const titleElement = document.querySelector(selector);
      if (titleElement && titleElement.textContent.trim()) {
        title = titleElement.textContent.trim();
        console.log('Found title:', title);
        break;
      }
    }

    this.videoInfo = {
      videoId,
      title,
      currentTime,
      url: window.location.href,
      platform: this.detectPlatform()
    };

    console.log('Final video info:', this.videoInfo);
  }

  extractYouTubeVideoId(url) {
    console.log('Extracting video ID from URL:', url);
    
    // More comprehensive patterns for YouTube video ID extraction
    const patterns = [
      // Standard watch URL
      /[?&]v=([^&\n?#]+)/,
      // Short URL
      /(?:youtu\.be\/)([^&\n?#]+)/,
      // Embed URL
      /(?:youtube\.com\/embed\/)([^&\n?#]+)/,
      // Alternative formats
      /(?:youtube\.com\/watch\?v=)([^&\n?#]+)/,
      /(?:youtube\.com\/watch\?.*v=)([^&\n?#]+)/
    ];

    for (const pattern of patterns) {
      const match = url.match(pattern);
      if (match && match[1]) {
        console.log('Video ID found with pattern:', pattern, 'Result:', match[1]);
        return match[1];
      }
    }
    
    console.log('No video ID found in URL');
    return null;
  }

  detectPlatform() {
    const hostname = window.location.hostname;
    if (hostname.includes('youtube.com') || hostname.includes('youtu.be')) {
      return 'youtube';
    } else if (hostname.includes('vimeo.com')) {
      return 'vimeo';
    } else if (hostname.includes('netflix.com')) {
      return 'netflix';
    }
    return 'unknown';
  }

  setupVideoListeners() {
    if (this.currentVideo) {
      this.currentVideo.addEventListener('timeupdate', () => {
        if (this.videoInfo) {
          this.videoInfo.currentTime = this.currentVideo.currentTime;
        }
      });
    }
  }

  setupURLChangeListener() {
    let lastUrl = location.href;
    
    // Use MutationObserver to detect URL changes
    const observer = new MutationObserver(() => {
      const url = location.href;
      if (url !== lastUrl) {
        lastUrl = url;
        console.log('URL changed to:', url);
        setTimeout(() => {
          this.detectVideo();
        }, 1500); // Wait a bit longer for YouTube to load
      }
    });

    observer.observe(document, { 
      subtree: true, 
      childList: true 
    });

    // Also listen for popstate events
    window.addEventListener('popstate', () => {
      console.log('Popstate event detected');
      setTimeout(() => {
        this.detectVideo();
      }, 1000);
    });
  }

  getVideoContext() {
    // Always refresh video info when requested
    this.extractVideoInfo();
    
    return {
      ...this.videoInfo,
      timestamp: this.formatTime(this.videoInfo?.currentTime || 0),
      hasVideoId: !!this.videoInfo?.videoId
    };
  }

  formatTime(seconds) {
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins}:${secs.toString().padStart(2, '0')}`;
  }
}

// Initialize video detector
const videoDetector = new VideoDetector();

// Listen for messages from popup
chrome.runtime.onMessage.addListener(function(request, sender, sendResponse) {
  console.log('Content script received message:', request);
  
  if (request.action === 'getVideoInfo') {
    // Force refresh of video info
    videoDetector.extractVideoInfo();
    
    setTimeout(() => {
      const videoContext = videoDetector.getVideoContext();
      console.log('Sending video context to popup:', videoContext);
      
      sendResponse({
        videoTitle: videoContext.title || 'No video detected',
        videoId: videoContext.videoId,
        platform: videoContext.platform,
        hasVideo: !!videoContext.videoId,
        url: window.location.href
      });
    }, 100);
    
    return true; // Keep message channel open for async response
    
  } else if (request.action === 'sendMessage') {
    handleChatMessage(request.message);
  } else if (request.action === 'botResponse') {
    console.log('Bot response received in content script:', request.message);
  }
});

async function handleChatMessage(message) {
  console.log('Handling chat message:', message);
  
  const videoContext = videoDetector.getVideoContext();
  console.log('Video context for chat:', videoContext);
  
  if (!videoContext.videoId) {
    console.log('No video ID found, sending error');
    chrome.runtime.sendMessage({
      action: 'botResponse',
      message: 'Please navigate to a YouTube video to start chatting about it.',
      success: false
    });
    return;
  }

  console.log('Sending to backend:', {
    videoId: videoContext.videoId,
    message: message,
    timestamp: videoContext.currentTime
  });

  // Send to background script to handle API call
  chrome.runtime.sendMessage({
    action: 'sendToBackend',
    message: message,
    videoId: videoContext.videoId,
    timestamp: videoContext.currentTime,
    platform: videoContext.platform
  });
}

// Debug logging
console.log('VideoBuddy content script loaded');
console.log('Current URL:', window.location.href);

// Test the video ID extraction immediately
const testVideoId = videoDetector.extractYouTubeVideoId(window.location.href);
console.log('Test video ID extraction result:', testVideoId);
