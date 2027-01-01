import React, { useState } from 'react';

function loadImage(url) {
  if (!url) return Promise.resolve(null);
  return new Promise(resolve => {
    const image = new Image();
    const finish = value => {
      clearTimeout(timer);
      image.onload = image.onerror = null;
      resolve(value);
    };
    const timer = setTimeout(() => finish(null), 12000);
    image.crossOrigin = 'anonymous';
    image.onload = () => finish(image);
    image.onerror = () => finish(null);
    image.src = url;
  });
}

async function renderCards(cards) {
  const columns = 4;
  const width = 244;
  const height = 340;
  const rows = Math.ceil(cards.length / columns);
  const scale = Math.min(1, 8192 / (rows * height));
  const canvas = document.createElement('canvas');
  canvas.width = Math.floor(columns * width * scale);
  canvas.height = Math.floor(rows * height * scale);
  const ctx = canvas.getContext('2d');
  if (!ctx || !canvas.width) throw new Error('이미지를 만들 수 없습니다.');
  ctx.scale(scale, scale);
  ctx.fillStyle = '#fff';
  ctx.fillRect(0, 0, columns * width, rows * height);
  ctx.textAlign = 'center';

  let missing = 0;
  for (let start = 0; start < cards.length; start += 4) {
    const batch = cards.slice(start, start + 4);
    const images = await Promise.all(batch.map(card => loadImage(card.image_url)));
    batch.forEach((card, column) => {
      const x = column * width + width / 2;
      const y = Math.floor(start / columns) * height + 8;
      const image = images[column];
      if (image) {
        const ratio = Math.min((width - 16) / image.naturalWidth, 276 / image.naturalHeight);
        const w = image.naturalWidth * ratio;
        const h = image.naturalHeight * ratio;
        ctx.drawImage(image, x - w / 2, y + (276 - h) / 2, w, h);
      } else {
        missing++;
        ctx.fillStyle = '#eef2f5';
        ctx.fillRect(x - 96, y, 192, 276);
        ctx.fillStyle = '#445564';
        ctx.font = '18px sans-serif';
        ctx.fillText('이미지 없음', x, y + 140);
      }
      ctx.fillStyle = '#18364b';
      ctx.font = 'bold 18px sans-serif';
      ctx.fillText(card.number || card.card_id, x, y + 298, width - 12);
      ctx.font = '18px sans-serif';
      ctx.fillText(card.name || '', x, y + 321, width - 12);
    });
  }
  const png = canvas.toDataURL('image/png');
  if (!png.startsWith('data:image/png;base64,')) throw new Error('PNG 파일을 만들 수 없습니다.');
  return { png, missing };
}

export function MarketImageDownload({ name, cards }) {
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState('');

  async function download() {
    setBusy(true);
    setMessage('장터용 이미지 만드는 중…');
    try {
      const { png, missing } = await renderCards(cards);
      const filename = `${(name.trim().replace(/[\\/:*?"<>|]/g, '_').slice(0, 100) || '판매묶음')}_장터용.png`;
      const native = window.CardnyangImageSave;
      if (native?.postMessage) {
        await new Promise((resolve, reject) => {
          const timer = setTimeout(() => {
            native.onmessage = null;
            reject(new Error('저장 결과를 확인하지 못했습니다. 다운로드 폴더를 확인해 주세요.'));
          }, 120000);
          native.onmessage = event => {
            clearTimeout(timer);
            native.onmessage = null;
            if (event.data === 'saved') resolve();
            else reject(new Error(event.data || '이미지 저장에 실패했습니다.'));
          };
          try {
            native.postMessage(JSON.stringify({ filename, png }));
          } catch (error) {
            clearTimeout(timer);
            native.onmessage = null;
            reject(error);
          }
        });
      } else if (/Android.*\bwv\b/.test(navigator.userAgent)) {
        throw new Error('이 앱 버전에서는 파일 저장 기능을 사용할 수 없습니다. 최신 APK를 설치해 주세요.');
      } else {
        const blob = await fetch(png).then(response => response.blob());
        const url = URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = url;
        link.download = filename;
        document.body.appendChild(link);
        link.click();
        link.remove();
        setTimeout(() => URL.revokeObjectURL(url), 60000);
      }
      setMessage((native ? '다운로드 폴더에 저장했습니다.' : 'PNG 다운로드를 요청했습니다.') +
        (missing ? ` 이미지가 없는 카드 ${missing}장은 번호와 이름을 넣었습니다.` : ''));
    } catch (error) {
      setMessage(error.message || '이미지를 저장하지 못했습니다.');
    } finally {
      setBusy(false);
    }
  }

  return <div className="market-image-control">
    <button type="button" className="market-image-download" disabled={busy || !cards.length} onClick={download}>
      이미지 다운로드
    </button>
    {message && <small role="status">{message}</small>}
  </div>;
}
