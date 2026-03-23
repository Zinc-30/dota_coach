/**
 * 首屏页面
 * 用户粘贴截图的入口
 */

import React, { useState } from 'react';
import type { RecognitionResponse } from '../types/index';
import { ScreenshotPasteZone } from '../components/ScreenshotPasteZone';

interface PastePageProps {
  onScreenshotRecognized: (response: RecognitionResponse) => void;
}

export const PastePage: React.FC<PastePageProps> = ({ onScreenshotRecognized }) => {
  const [isLoading, setIsLoading] = useState(false);

  const handleScreenshotSelected = (response: RecognitionResponse) => {
    setIsLoading(true);
    // 模拟网络延迟
    setTimeout(() => {
      setIsLoading(false);
      onScreenshotRecognized(response);
    }, 500);
  };

  return (
    <ScreenshotPasteZone
      onScreenshotSelected={handleScreenshotSelected}
      isLoading={isLoading}
    />
  );
};
