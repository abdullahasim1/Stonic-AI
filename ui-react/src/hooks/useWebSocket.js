// WebSocket is managed centrally in App.jsx via window._ws
// This hook is kept for backward compatibility

export function useWebSocket() {
  const send = (data) => window._ws?.readyState === 1 && window._ws.send(JSON.stringify(data))
  return { send }
}
