// DOM 요소
const chatContainer = document.getElementById('chatContainer');
const messageInput = document.getElementById('messageInput');
const sendBtn = document.getElementById('sendBtn');
const newChatBtn = document.getElementById('newChatBtn');

// 입력 필드 자동 높이 조절
messageInput.addEventListener('input', function() {
    this.style.height = 'auto';
    this.style.height = Math.min(this.scrollHeight, 200) + 'px';
    
    // 입력이 있으면 전송 버튼 활성화
    sendBtn.disabled = this.value.trim() === '';
});

// Enter 키로 전송 (Shift+Enter는 줄바꿈)
messageInput.addEventListener('keydown', function(e) {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        const message = this.value.trim();
        // 빈 메시지나 너무 짧은 메시지(1글자 이하)는 무시
        if (message && message.length > 1 && !sendBtn.disabled && !isSending) {
            sendMessage();
        }
    }
});

// 전송 버튼 클릭
sendBtn.addEventListener('click', sendMessage);

// 새 대화 버튼
newChatBtn.addEventListener('click', function() {
    if (confirm('새 대화를 시작하시겠습니까?')) {
        clearChat();
    }
});

// 환영 메시지 제거
function removeWelcomeMessage() {
    const welcomeMsg = document.querySelector('.welcome-message');
    if (welcomeMsg) {
        welcomeMsg.remove();
    }
}

// 메시지 전송 중복 방지
let isSending = false;

// 메시지 전송
async function sendMessage() {
    // 중복 전송 방지
    if (isSending) return;
    
    const message = messageInput.value.trim();
    
    // 빈 메시지나 너무 짧은 메시지(1글자 이하)는 무시
    if (!message || message.length <= 1) {
        return;
    }
    
    // 전송 중 플래그 설정
    isSending = true;
    sendBtn.disabled = true;
    
    // 환영 메시지 제거
    removeWelcomeMessage();
    
    // 사용자 메시지 표시
    addMessage('user', message);
    
    // 입력 필드 초기화
    messageInput.value = '';
    messageInput.style.height = 'auto';
    
    // 로딩 메시지 표시
    const loadingId = addMessage('bot', '', true);
    
    try {
        // API 호출
        const response = await fetch('/api/chat', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ message: message })
        });
        
        const data = await response.json();
        
        // 로딩 메시지 제거
        removeMessage(loadingId);
        
        if (response.ok) {
            // 봇 답변 표시
            addMessage('bot', data.answer);
        } else {
            // 오류 메시지 표시
            addMessage('bot', `❌ 오류: ${data.error || '알 수 없는 오류가 발생했습니다.'}\n\n${data.details || ''}`);
        }
    } catch (error) {
        // 로딩 메시지 제거
        removeMessage(loadingId);
        
        // 네트워크 오류 등
        addMessage('bot', `❌ 연결 오류: ${error.message}\n\n서버가 실행 중인지 확인해주세요.`);
    } finally {
        // 전송 완료 후 플래그 해제
        isSending = false;
        sendBtn.disabled = false;
    }
    
    // 스크롤을 맨 아래로
    scrollToBottom();
}

// 메시지 추가
function addMessage(role, content, isLoading = false) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${role}`;
    messageDiv.id = `msg-${Date.now()}-${Math.random()}`;
    
    const avatar = document.createElement('div');
    avatar.className = 'message-avatar';
    avatar.textContent = role === 'user' ? 'U' : 'AI';
    
    const contentDiv = document.createElement('div');
    contentDiv.className = 'message-content';
    
    if (isLoading) {
        contentDiv.className += ' loading';
        contentDiv.innerHTML = `
            <div class="typing-indicator">
                <span></span>
                <span></span>
                <span></span>
            </div>
            <span>답변을 생성하고 있습니다...</span>
        `;
    } else {
        // 마크다운 스타일 간단 처리 (줄바꿈 등)
        const formattedContent = content
            .split('\n')
            .map(line => line.trim() ? `<p>${escapeHtml(line)}</p>` : '<br>')
            .join('');
        contentDiv.innerHTML = formattedContent;
    }
    
    messageDiv.appendChild(avatar);
    messageDiv.appendChild(contentDiv);
    chatContainer.appendChild(messageDiv);
    
    scrollToBottom();
    
    return messageDiv.id;
}

// 메시지 제거
function removeMessage(messageId) {
    const message = document.getElementById(messageId);
    if (message) {
        message.remove();
    }
}

// 채팅 초기화
function clearChat() {
    chatContainer.innerHTML = `
        <div class="welcome-message">
            <h2>원하는 대학 정보를 입력하세요</h2>
        </div>
    `;
}

// HTML 이스케이프
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// 스크롤을 맨 아래로
function scrollToBottom() {
    chatContainer.scrollTop = chatContainer.scrollHeight;
}

// 페이지 로드 시 입력 필드에 포커스
window.addEventListener('load', () => {
    messageInput.focus();
});

