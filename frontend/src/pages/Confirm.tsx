/**
 * 确认页面
 * 用户修正识别结果的界面
 */

import React from 'react';
import type { DraftState, RecognitionResponse } from '../types/index';
import { ConfirmationBoard } from '../components/ConfirmationBoard';

interface ConfirmPageProps {
  recognitionResponse: RecognitionResponse;
  onConfirm: (draftState: DraftState) => void;
  onCancel: () => void;
}

export const ConfirmPage: React.FC<ConfirmPageProps> = ({
  recognitionResponse,
  onConfirm,
  onCancel,
}) => {
  const [draftState, setDraftState] = React.useState<DraftState | null>(
    recognitionResponse.success && recognitionResponse.draft_state
      ? recognitionResponse.draft_state
      : null
  );

  React.useEffect(() => {
    if (recognitionResponse.success && recognitionResponse.draft_state) {
      setDraftState(recognitionResponse.draft_state);
    }
  }, [recognitionResponse]);

  if (!recognitionResponse.success || !recognitionResponse.draft_state || !draftState) {
    return (
      <div className="error-page">
        <h1>识别失败</h1>
        <p>{recognitionResponse.error || '无法识别截图，请重试'}</p>
        <button onClick={onCancel}>返回粘贴页</button>
        <style>{`
          .error-page {
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            height: 100vh;
            background: #f5f5f5;
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', sans-serif;
          }
          h1 {
            color: #ef4444;
            margin-bottom: 8px;
          }
          p {
            color: #666;
            margin-bottom: 20px;
          }
          button {
            padding: 10px 20px;
            background: #1e3c72;
            color: white;
            border: none;
            border-radius: 6px;
            cursor: pointer;
          }
        `}</style>
      </div>
    );
  }

  return (
    <ConfirmationBoard
      draftState={draftState}
      onDraftStateChange={setDraftState}
      onConfirm={() => onConfirm(draftState)}
    />
  );
};
