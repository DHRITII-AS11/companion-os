import { api } from "../api";

type Envelope<T> = { data: T; meta?: { api_version?: string; request_id?: string } };
type Conversation = { conversation_id: string; messages: Array<{ role: string; content: string }> };
type TaskSnapshot = { task_id: string; status: string };

function newIdempotencyKey(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") return crypto.randomUUID();
  return `voice-${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

function waitForNextPoll(signal: AbortSignal, delayMs: number): Promise<void> {
  return new Promise((resolve, reject) => {
    if (signal.aborted) {
      reject(new Error("Request cancelled."));
      return;
    }
    const timer = window.setTimeout(done, delayMs);
    function cleanup() {
      window.clearTimeout(timer);
      signal.removeEventListener("abort", abort);
    }
    function done() {
      cleanup();
      resolve();
    }
    function abort() {
      cleanup();
      reject(new Error("Request cancelled."));
    }
    signal.addEventListener("abort", abort, { once: true });
  });
}

/**
 * Reuses Landing's authenticated, idempotent conversation/task admission API.
 * Voice is only an input surface: the backend remains responsible for principal
 * identity, task admission, policy and response generation. Capability execution
 * is explicitly kept at suggest_only.
 */
export function createLandingTaskAdmissionAdapter(characterId: number) {
  if (!Number.isSafeInteger(characterId) || characterId <= 0) {
    throw new Error("A valid Character Studio character ID is required.");
  }
  let conversationId: string | null = null;
  let conversationPending: Promise<string> | null = null;

  const ensureConversation = async (signal: AbortSignal): Promise<string> => {
    if (conversationId) return conversationId;
    if (!conversationPending) {
      conversationPending = api.post<Envelope<{ conversation_id: string }>>(
        "/api/v1/landing/conversations",
        { title: `Character Studio voice · ${characterId}` },
        { signal, timeoutMs: 20_000 },
      ).then(result => {
        const id = result?.data?.conversation_id;
        if (typeof id !== "string" || !id) throw new Error("Landing conversation admission returned an invalid response.");
        conversationId = id;
        return id;
      }).finally(() => { conversationPending = null; });
    }
    return conversationPending;
  };

  return async (rawText: string, signal: AbortSignal): Promise<string> => {
    const message = rawText.trim();
    if (!message || message.length > 12_000) throw new Error("Voice task text must contain 1–12,000 characters.");
    if (signal.aborted) throw new Error("Request cancelled.");

    const activeConversationId = await ensureConversation(signal);
    const idempotencyKey = newIdempotencyKey();
    const admissionResponse = await api.response(
      `/api/v1/landing/conversations/${encodeURIComponent(activeConversationId)}/tasks`,
      {
        method: "POST",
        headers: { "Idempotency-Key": idempotencyKey },
        body: JSON.stringify({
          message,
          execution_preference: "suggest_only",
          client_context: {
            surface: "character_studio_voice",
            character_id: String(characterId),
          },
        }),
        signal,
      },
      30_000,
    );
    const admission = await admissionResponse.json() as Envelope<{ task: TaskSnapshot }>;
    const taskId = admission?.data?.task?.task_id;
    if (typeof taskId !== "string" || !taskId) throw new Error("Landing task admission returned an invalid task.");

    const cancelAdmittedTask = () => {
      void api.post(
        `/api/v1/landing/tasks/${encodeURIComponent(taskId)}/cancel`,
        { reason: "voice_turn_interrupted" },
        { timeoutMs: 8_000 },
      ).catch(() => undefined);
    };
    signal.addEventListener("abort", cancelAdmittedTask, { once: true });

    try {
      for (let attempt = 0; attempt < 225; attempt += 1) {
        if (signal.aborted) throw new Error("Request cancelled.");
        const [taskEnvelope, conversationEnvelope] = await Promise.all([
          api.get<Envelope<{ task: TaskSnapshot }>>(
            `/api/v1/landing/tasks/${encodeURIComponent(taskId)}`,
            { signal, timeoutMs: 15_000 },
          ),
          api.get<Envelope<Conversation>>(
            `/api/v1/landing/conversations/${encodeURIComponent(activeConversationId)}`,
            { signal, timeoutMs: 15_000 },
          ),
        ]);
        const status = taskEnvelope?.data?.task?.status;
        const messages = conversationEnvelope?.data?.messages;
        if (status === "failed") throw new Error("The admitted Landing task failed before producing a response.");
        if (status === "cancelled") throw new Error("The admitted Landing task was cancelled.");
        if (status === "completed" || status === "partially_completed") {
          const assistantMessage = Array.isArray(messages)
            ? [...messages].reverse().find(item => item?.role === "assistant" && typeof item.content === "string")
            : undefined;
          if (assistantMessage?.content?.trim()) return assistantMessage.content.trim();
          throw new Error("Landing completed the task without returning an assistant response.");
        }
        await waitForNextPoll(signal, 400);
      }
      throw new Error("The Landing task did not finish within the voice response window.");
    } finally {
      signal.removeEventListener("abort", cancelAdmittedTask);
    }
  };
}
