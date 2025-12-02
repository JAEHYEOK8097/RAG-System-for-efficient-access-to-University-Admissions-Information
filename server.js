const express = require('express');
const cors = require('cors');
const path = require('path');
const axios = require('axios');

const app = express();
const PORT = 3000;

// 미들웨어
app.use(cors());
app.use(express.json());
app.use(express.static('public'));

// Python RAG API 서버 URL
// 포트 5000이 사용 중이면 5001 사용
const RAG_API_URL = process.env.RAG_API_URL || 'http://localhost:5001';

// 정적 파일 제공
app.get('/', (req, res) => {
    res.sendFile(path.join(__dirname, 'public', 'index.html'));
});

// 채팅 API 엔드포인트
app.post('/api/chat', async (req, res) => {
    try {
        const { message } = req.body;
        
        if (!message) {
            return res.status(400).json({ error: '메시지가 필요합니다.' });
        }

        // Python RAG API로 요청 전달
        const response = await axios.post(`${RAG_API_URL}/api/rag/query`, {
            query: message
        }, {
            timeout: 60000 // 60초 타임아웃
        });

        res.json({
            answer: response.data.answer,
            sources: response.data.sources || []
        });
    } catch (error) {
        console.error('RAG API 오류:', error.message);
        
        // Python 서버가 실행되지 않은 경우
        if (error.code === 'ECONNREFUSED') {
            return res.status(503).json({ 
                error: 'RAG 서버에 연결할 수 없습니다. Python 서버가 실행 중인지 확인하세요.',
                details: '터미널에서 "python rag_api.py"를 실행하세요.'
            });
        }
        
        // 403 오류는 OpenAI API 키 문제일 수 있음
        if (error.response && error.response.status === 403) {
            return res.status(403).json({ 
                error: 'OpenAI API 인증 오류가 발생했습니다.',
                details: '환경변수 OPENAI_API_KEY가 올바르게 설정되어 있는지 확인하세요.'
            });
        }
        
        res.status(500).json({ 
            error: '답변 생성 중 오류가 발생했습니다.',
            details: error.message 
        });
    }
});

// 서버 시작
app.listen(PORT, () => {
    console.log(`🚀 서버가 http://localhost:${PORT} 에서 실행 중입니다.`);
    console.log(`📝 브라우저에서 http://localhost:${PORT} 를 열어주세요.`);
    console.log(`⚠️  Python RAG API 서버도 함께 실행해야 합니다: python rag_api.py`);
});

