const form = document.querySelector('#chat-form');
const input = document.querySelector('#message');
const messages = document.querySelector('#messages');
const errorBox = document.querySelector('#error');
const sessionId = window.crypto?.randomUUID?.() ?? `web-${Date.now()}-${Math.random()}`;

// Final local orchestration path:
// browser -> n8n webhook -> Python/FastAPI -> n8n routing -> browser/Gmail.
const N8N_WEBHOOK_URL = window.TAJA_N8N_WEBHOOK_URL
  ?? 'http://localhost:5678/webhook/taja-support-chat';

const defaultPlaceholder = input.placeholder || 'Type a question or enter 0 for the menu';
let pendingEscalation = null;

function addMessage(text, type, meta = '') {
  const bubble = document.createElement('div');
  bubble.className = `message ${type}`;
  bubble.textContent = text;
  if (meta) {
    const small = document.createElement('small');
    small.textContent = meta;
    bubble.appendChild(small);
  }
  messages.appendChild(bubble);
  messages.scrollTop = messages.scrollHeight;
}

function setEmailCaptureMode(enabled) {
  input.type = enabled ? 'email' : 'text';
  input.placeholder = enabled
    ? 'Enter the email address Taja should contact'
    : defaultPlaceholder;
}

function isValidEmail(value) {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(String(value || '').trim());
}

async function sendMessage(message) {
  const payload = {
    session_id: sessionId,
    message,
    channel: 'web-chat',
    source: 'taja-web-support-chat',
    sender: { name: 'Website Chat Visitor' }
  };

  // If n8n previously told the browser that human review is needed, the next
  // customer message is treated as the contact email for that same case.
  if (pendingEscalation) {
    payload.contact_email = message.trim();
    payload.pending_escalation = pendingEscalation;
  }

  // text/plain keeps the local cross-origin request simple and avoids a browser
  // preflight. The n8n Normalise node parses this JSON string safely.
  const response = await fetch(N8N_WEBHOOK_URL, {
    method: 'POST',
    headers: {'Content-Type': 'text/plain;charset=UTF-8'},
    body: JSON.stringify(payload)
  });

  if (!response.ok) {
    throw new Error(`Support workflow request failed with status ${response.status}`);
  }

  return response.json();
}

form.addEventListener('submit', async (event) => {
  event.preventDefault();
  errorBox.textContent = '';
  const message = input.value.trim();
  if (!message) return;

  if (pendingEscalation && !isValidEmail(message)) {
    errorBox.textContent = 'Please enter a valid email address so Taja can contact you about this case.';
    input.focus();
    return;
  }

  input.value = '';
  addMessage(message, 'user');
  input.disabled = true;

  try {
    const result = await sendMessage(message);

    if (result.awaiting_contact_email && result.pending_escalation) {
      pendingEscalation = result.pending_escalation;
      setEmailCaptureMode(true);
    } else if (result.escalation_sent) {
      pendingEscalation = null;
      setEmailCaptureMode(false);
    }

    const meta = result.escalation_sent
      ? `Escalated · ${result.case_reference ?? 'case created'}`
      : result.awaiting_contact_email
        ? `Human review required · ${result.case_reference ?? 'case created'}`
        : result.requires_human
          ? `Human review · ${result.case_reference ?? 'case created'}`
          : '';

    addMessage(result.reply ?? 'No reply returned.', 'bot', meta);
  } catch (error) {
    errorBox.textContent = `${error.message}. Confirm the n8n operational workflow is published and the Python API is running.`;
  } finally {
    input.disabled = false;
    input.focus();
  }
});

addMessage('Welcome. Type hello to choose a language, or ask a question directly.', 'bot');
