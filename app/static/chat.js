const TIMEOUT_MS = 30_000;
const ERROR_TEXT = "Something went wrong and your question wasn't answered. Please try again.";

const chatLog = document.getElementById("chat-log");
const form = document.getElementById("chat-form");
const input = document.getElementById("message-input");
const sendButton = document.getElementById("send-button");
const errorMessage = document.getElementById("error-message");
const suggestions = document.getElementById("suggestions");

let waiting = false;

function updateSendButton() {
  sendButton.disabled = waiting || input.value.trim() === "";
}

// textContent, never innerHTML: a reply containing HTML must not run as code.
function addMessage(text, sender) {
  const bubble = document.createElement("div");
  bubble.className = `message ${sender}`;
  const paragraph = document.createElement("p");
  paragraph.textContent = text;
  bubble.append(paragraph);
  chatLog.append(bubble);
  chatLog.scrollTop = chatLog.scrollHeight;
  return bubble;
}

function addSources(bubble, sources) {
  if (sources.length === 0) return;
  const line = document.createElement("p");
  line.className = "sources";
  line.textContent = `FAQs checked: ${sources.join(", ")}`;
  bubble.append(line);
  chatLog.scrollTop = chatLog.scrollHeight;
}

async function askApi(message) {
  const response = await fetch("/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message }),
    signal: AbortSignal.timeout(TIMEOUT_MS),
  });
  if (!response.ok) throw new Error(`The API returned ${response.status}`);
  return response.json();
}

async function send(message) {
  if (waiting || message === "") return;

  waiting = true;
  errorMessage.hidden = true;
  suggestions.hidden = true;
  input.value = "";
  updateSendButton();

  const question = addMessage(message, "user");
  const typing = addMessage("FinChat is typing…", "bot typing");

  try {
    const reply = await askApi(message);
    typing.remove();
    addSources(addMessage(reply.answer, "bot"), reply.sources);
  } catch (error) {
    console.error(error);
    typing.remove();
    question.remove();
    // Put the question back so the user can retry without retyping it.
    if (input.value === "") input.value = message;
    errorMessage.textContent = ERROR_TEXT;
    errorMessage.hidden = false;
  } finally {
    waiting = false;
    updateSendButton();
    input.focus();
  }
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  send(input.value.trim());
});

input.addEventListener("input", updateSendButton);

suggestions.addEventListener("click", (event) => {
  if (event.target instanceof HTMLButtonElement) send(event.target.textContent);
});

updateSendButton();
