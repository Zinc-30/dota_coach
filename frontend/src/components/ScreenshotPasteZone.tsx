/**
 * 首屏粘贴截图组件
 * S06 核心交互：支持粘贴截图并自动触发识别请求
 */

import React, { useCallback, useRef, useState } from 'react';
import type { RecognitionResponse } from '../types/index';
import { recognizeScreenshot } from '../services/recognitionApi';

interface ScreenshotPasteZoneProps {
  onScreenshotSelected: (response: RecognitionResponse) => void;
  isLoading?: boolean;
}

export const ScreenshotPasteZone: React.FC<ScreenshotPasteZoneProps> = ({
  onScreenshotSelected,
  isLoading = false,
}) => {
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [dragActive, setDragActive] = useState(false);
  const [error, setError] = useState<string | null>(null);

  /**
   * 将图像转换为 Base64 并提交识别请求
   */
  const processImage = useCallback(async (file: File) => {
    if (!file.type.includes('image')) {
      setError('请选择图像文件');
      return;
    }

    const reader = new FileReader();
    reader.onload = async (event) => {
      const base64String = event.target?.result as string;
      if (!base64String) {
        setError('无法读取图像');
        return;
      }

      // 移除 data:image/...;base64, 前缀
      const base64Data = base64String.split(',')[1] || base64String;

      // 触发识别请求
      const response = await recognizeScreenshot(base64Data);
      if (response.success) {
        setError(null);
      } else {
        setError(response.error || '识别失败，请重试');
      }
      onScreenshotSelected(response);
    };

    reader.onerror = () => {
      setError('无法读取文件');
    };

    reader.readAsDataURL(file);
  }, [onScreenshotSelected]);

  /**
   * 处理粘贴事件
   * 支持从剪贴板直接粘贴截图
   */
  const handlePaste = useCallback(async (e: ClipboardEvent) => {
    e.preventDefault();
    setError(null);

    const items = e.clipboardData?.items;
    if (!items) {
      setError('未检测到剪贴板内容');
      return;
    }

    for (let item of items) {
      if (item.type.includes('image')) {
        const file = item.getAsFile();
        if (file) {
          await processImage(file);
          return;
        }
      }
    }

    setError('剪贴板中没有图像，请粘贴截图');
  }, [processImage]);

  /**
   * 处理拖拽上传
   */
  const handleDragOver = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setDragActive(true);
  };

  const handleDragLeave = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setDragActive(false);
  };

  const handleDrop = async (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setDragActive(false);
    setError(null);

    const files = e.dataTransfer.files;
    if (files && files.length > 0) {
      const file = files[0];
      if (file.type.includes('image')) {
        await processImage(file);
      } else {
        setError('请上传图像文件');
      }
    }
  };

  /**
   * 处理文件选择
   */
  const handleFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = e.currentTarget.files;
    if (files && files.length > 0) {
      await processImage(files[0]);
    }
  };

  // 挂载粘贴事件监听
  React.useEffect(() => {
    window.addEventListener('paste', handlePaste as EventListener);
    return () => {
      window.removeEventListener('paste', handlePaste as EventListener);
    };
  }, [handlePaste]);

  return (
    <div className="screenshot-paste-zone-container">
      <div className="paste-zone-header">
        <h1>Dota 2 Ability Draft 助手</h1>
        <p className="subtitle">粘贴或拖拽截图，自动识别英雄与技能</p>
      </div>

      <div
        className={`paste-zone ${dragActive ? 'active' : ''} ${isLoading ? 'loading' : ''}`}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
      >
        {isLoading ? (
          <div className="loading-indicator">
            <div className="spinner"></div>
            <p>正在识别截图...</p>
          </div>
        ) : (
          <>
            <svg className="paste-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor">
              <path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2" />
              <path d="M9 2h6v4H9z" />
              <rect x="9" y="13" width="2" height="4" />
              <rect x="13" y="13" width="2" height="4" />
            </svg>
            <p className="main-text">粘贴截图</p>
            <p className="sub-text">或拖拽文件到此处</p>
          </>
        )}
      </div>

      <div className="paste-zone-footer">
        <button
          onClick={() => fileInputRef.current?.click()}
          disabled={isLoading}
          className="select-file-btn"
        >
          选择文件
        </button>
        <input
          ref={fileInputRef}
          type="file"
          accept="image/*"
          onChange={handleFileChange}
          style={{ display: 'none' }}
        />
      </div>

      {error && <div className="error-message">{error}</div>}

      <style>{`
        .screenshot-paste-zone-container {
          display: flex;
          flex-direction: column;
          height: 100vh;
          background: linear-gradient(135deg, #1e3c72 0%, #2a5298 100%);
          color: #fff;
          font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', 'Oxygen',
            'Ubuntu', 'Cantarell', 'Fira Sans', 'Droid Sans', 'Helvetica Neue', sans-serif;
        }

        .paste-zone-header {
          padding: 40px 20px 20px;
          text-align: center;
        }

        .paste-zone-header h1 {
          margin: 0;
          font-size: 32px;
          font-weight: 700;
          margin-bottom: 8px;
        }

        .subtitle {
          margin: 0;
          font-size: 16px;
          opacity: 0.9;
          font-weight: 300;
        }

        .paste-zone {
          flex: 1;
          display: flex;
          flex-direction: column;
          align-items: center;
          justify-content: center;
          margin: 40px;
          border: 2px dashed rgba(255, 255, 255, 0.3);
          border-radius: 12px;
          background: rgba(255, 255, 255, 0.05);
          cursor: pointer;
          transition: all 0.3s ease;
          position: relative;
        }

        .paste-zone.active {
          border-color: rgba(255, 255, 255, 0.8);
          background: rgba(255, 255, 255, 0.1);
          transform: scale(1.02);
        }

        .paste-zone.loading {
          cursor: not-allowed;
          opacity: 0.8;
        }

        .loading-indicator {
          display: flex;
          flex-direction: column;
          align-items: center;
          gap: 20px;
        }

        .spinner {
          width: 50px;
          height: 50px;
          border: 3px solid rgba(255, 255, 255, 0.2);
          border-top-color: #fff;
          border-radius: 50%;
          animation: spin 1s linear infinite;
        }

        @keyframes spin {
          to {
            transform: rotate(360deg);
          }
        }

        .loading-indicator p {
          margin: 0;
          font-size: 16px;
          opacity: 0.9;
        }

        .paste-icon {
          width: 80px;
          height: 80px;
          margin-bottom: 20px;
          opacity: 0.8;
        }

        .main-text {
          margin: 0;
          font-size: 24px;
          font-weight: 600;
        }

        .sub-text {
          margin: 8px 0 0 0;
          font-size: 14px;
          opacity: 0.7;
        }

        .paste-zone-footer {
          padding: 20px;
          text-align: center;
        }

        .select-file-btn {
          padding: 12px 32px;
          font-size: 14px;
          font-weight: 600;
          color: #1e3c72;
          background: #fff;
          border: none;
          border-radius: 6px;
          cursor: pointer;
          transition: all 0.2s ease;
        }

        .select-file-btn:hover:not(:disabled) {
          transform: translateY(-2px);
          box-shadow: 0 4px 12px rgba(0, 0, 0, 0.2);
        }

        .select-file-btn:disabled {
          opacity: 0.5;
          cursor: not-allowed;
        }

        .error-message {
          position: fixed;
          bottom: 20px;
          left: 50%;
          transform: translateX(-50%);
          background: #ff6b6b;
          color: white;
          padding: 12px 20px;
          border-radius: 6px;
          font-size: 14px;
          box-shadow: 0 4px 12px rgba(0, 0, 0, 0.2);
          animation: slideUp 0.3s ease;
        }

        @keyframes slideUp {
          from {
            opacity: 0;
            transform: translateX(-50%) translateY(20px);
          }
          to {
            opacity: 1;
            transform: translateX(-50%) translateY(0);
          }
        }
      `}</style>
    </div>
  );
};
