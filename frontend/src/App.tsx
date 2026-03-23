/**
 * 主应用入口
 * 管理页面导航和全局状态
 */

import React, { useState } from 'react';
import type { RecognitionResponse, DraftState } from './types/index';
import { PastePage } from './pages/Paste';
import { ConfirmPage } from './pages/Confirm';
import { confirmDraft } from './services/confirmApi';

type PageState = 'paste' | 'confirm' | 'recommendation';

export const App: React.FC = () => {
  const [currentPage, setCurrentPage] = useState<PageState>('paste');
  const [recognitionResponse, setRecognitionResponse] = useState<RecognitionResponse | null>(null);
  const [isConfirming, setIsConfirming] = useState(false);
  const [confirmError, setConfirmError] = useState<string | null>(null);
  const [draftId, setDraftId] = useState<string | null>(null);

  const handleScreenshotRecognized = (response: RecognitionResponse) => {
    setRecognitionResponse(response);
    if (response.success) {
      setCurrentPage('confirm');
    }
  };

  const handleConfirm = async (draftState: DraftState) => {
    console.log('Draft state confirmed:', draftState);
    setIsConfirming(true);
    setConfirmError(null);

    const response = await confirmDraft(draftState);

    if (response.success) {
      setDraftId(response.draft_id || null);
      setCurrentPage('recommendation');
    } else {
      setConfirmError(response.error || 'Failed to confirm draft state');
    }

    setIsConfirming(false);
  };

  const handleCancel = () => {
    setCurrentPage('paste');
    setRecognitionResponse(null);
  };

  return (
    <div className="app">
      {currentPage === 'paste' && (
        <PastePage onScreenshotRecognized={handleScreenshotRecognized} />
      )}
      
      {currentPage === 'confirm' && recognitionResponse && (
        <ConfirmPage
          recognitionResponse={recognitionResponse}
          onConfirm={handleConfirm}
          onCancel={handleCancel}
        />
      )}

      {isConfirming && (
        <div style={{
          position: 'fixed', top: 0, left: 0, right: 0, bottom: 0,
          background: 'rgba(255,255,255,0.7)', zIndex: 1000,
          display: 'flex', alignItems: 'center', justifyContent: 'center'
        }}>
          <div style={{ padding: 20, background: '#fff', borderRadius: 8, boxShadow: '0 4px 12px rgba(0,0,0,0.1)' }}>
            <h2>正在确认并生成推荐...</h2>
          </div>
        </div>
      )}

      {currentPage === 'recommendation' && (
        <div style={{ padding: 40, textAlign: 'center', fontFamily: 'sans-serif' }}>
          <h2>✅ 确认成功！进入推荐分析阶段</h2>
          <p>Draft ID: {draftId}</p>
          <p>待 S08 推荐引擎提供内容...</p>
          <button 
            style={{ padding: '12px 24px', fontSize: 16, cursor: 'pointer', marginTop: 20 }}
            onClick={() => setCurrentPage('paste')}
          >
            返回首页
          </button>
        </div>
      )}

      {confirmError && (
        <div style={{
          position: 'fixed', bottom: 20, right: 20, background: '#e74c3c', color: 'white',
          padding: '16px', borderRadius: 8, boxShadow: '0 4px 12px rgba(0,0,0,0.2)',
          fontFamily: 'sans-serif'
        }}>
          <h3 style={{ margin: '0 0 10px 0' }}>确认失败</h3>
          <p style={{ margin: '0 0 10px 0' }}>{confirmError}</p>
          <button onClick={() => setConfirmError(null)}>关闭</button>
        </div>
      )}

      <style>{`
        * {
          box-sizing: border-box;
        }
        body {
          margin: 0;
          padding: 0;
          font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
        }
        .app {
          width: 100%;
          height: 100vh;
          overflow: hidden;
        }
      `}</style>
    </div>
  );
};

export default App;
