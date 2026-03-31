import React, { useState } from 'react';

interface DotaEntityIconProps {
  iconUrl?: string;
  /** 无图时的缩写占位 */
  fallbackText: string;
  size?: number;
  className?: string;
}

export const DotaEntityIcon: React.FC<DotaEntityIconProps> = ({
  iconUrl,
  fallbackText,
  size = 44,
  className = '',
}) => {
  const [failed, setFailed] = useState(false);
  const showImg = Boolean(iconUrl) && !failed;

  if (!showImg) {
    const t = (fallbackText || '?').slice(0, 3);
    return (
      <div
        className={`dota-entity-icon-fallback ${className}`}
        style={{
          width: size,
          height: size,
          fontSize: Math.max(10, size * 0.28),
        }}
        title={fallbackText}
      >
        {t}
      </div>
    );
  }

  return (
    <img
      className={`dota-entity-icon-img ${className}`}
      src={iconUrl}
      alt=""
      width={size}
      height={size}
      loading="lazy"
      decoding="async"
      onError={() => setFailed(true)}
    />
  );
};
