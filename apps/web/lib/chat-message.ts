import type {
  ChatMessageView,
  SSEParsedEvent,
  ChatProgressCode,
  CitationItem,
} from "@pansgpt/types";
import { parsePublicProgressUpdates } from "./public-progress.ts";
import { publicFailure } from "./chat-recovery.ts";

export const CHAT_PROGRESS_LABELS: Record<ChatProgressCode, string> = {
  reviewing_request: "Reviewing your request.",
  checking_materials: "Checking your course materials.",
  searching_sources: "Checking external sources.",
  reading_document: "Reading the selected document.",
  analysing_image: "Analysing the attached image.",
  creating_materials: "Preparing your study materials.",
  using_tool: "Running a study tool.",
  writing_response: "Preparing your response.",
  planning_presentation: "Planning your presentation.",
  creating_presentation: "Designing and validating your slides.",
  presentation_ready: "Presentation ready to preview.",
};

/** Keep the real task heading when a slow response needs a separate wait hint. */
export function thinkingHeading(message: ChatMessageView): string {
  const label = message.progress
    ?.slice()
    .reverse()
    .find((update) => !message.activity || update.code === message.activity)?.label;
  return (
    label || (message.activity ? CHAT_PROGRESS_LABELS[message.activity] : undefined) || "Thinking…"
  );
}

export function publicProgressLines(text: string | undefined): string[] {
  const allowed = new Set(Object.values(CHAT_PROGRESS_LABELS));
  return [
    ...new Set(
      (text || "")
        .split("\n")
        .map((line) => line.trim())
        .filter((line) => allowed.has(line))
    ),
  ];
}

export function documentSources(citations: CitationItem[], byPage = false): CitationItem[] {
  const seen = new Set<string>();
  return citations.filter((citation) => {
    const key =
      citation.source_type === "web"
        ? `web:${citation.url || citation.title}`
        : citation.source_type === "attachment"
          ? `attachment:${citation.attachment_id || citation.title}`
          : `doc:${citation.document_id || citation.title}${byPage ? `:${citation.page_start || ""}` : ""}`;
    if (seen.has(key)) return false;
    seen.add(key);
    return true;
  });
}

/** Apply only parser-validated events. A terminal error survives a later done frame. */
export function applyChatEvent(message: ChatMessageView, event: SSEParsedEvent): ChatMessageView {
  switch (event.event) {
    case "activity":
      return message.status === "running" ? { ...message, recovery: undefined } : message;
    case "recovery":
      // Transport failover is routine. Only the elapsed-time timer may show
      // the slow status; switching providers must not create a warning.
      return message;
    case "public_progress":
      return {
        ...message,
        recovery: undefined,
        progress: parsePublicProgressUpdates([...(message.progress ?? []), event.data]),
        activity: event.data.code,
      };
    case "text_chunk":
      return {
        ...message,
        content: message.content + (event.data.token ?? event.data.delta ?? ""),
        recovery: undefined,
      };
    case "thinking_chunk": {
      const stage = Object.entries(CHAT_PROGRESS_LABELS).find(([code]) => code === event.data.code);
      const label = stage?.[1];
      const incoming = label ? [label] : publicProgressLines(event.data.token ?? event.data.delta);
      const progress = [...new Set([...publicProgressLines(message.thinking), ...incoming])];
      return incoming.length
        ? {
            ...message,
            recovery: undefined,
            thinking: progress.join("\n"),
            ...(stage ? { activity: stage[0] as ChatProgressCode } : {}),
          }
        : message;
    }
    case "citations":
      return { ...message, citations: event.data };
    case "tool_start": {
      const tool = { ...event.data, status: "running" as const };
      const others = (message.tools ?? []).filter((item) => item.call_id !== tool.call_id);
      return { ...message, tools: [...others, tool] };
    }
    case "tool_end": {
      const previous = message.tools?.find((item) => item.call_id === event.data.call_id);
      const tool = {
        ...previous,
        ...event.data,
        tool_name: event.data.tool_name ?? previous?.tool_name ?? "tool",
        status: event.data.status === "error" ? ("error" as const) : ("success" as const),
      };
      return {
        ...message,
        tools: [...(message.tools ?? []).filter((item) => item.call_id !== tool.call_id), tool],
      };
    }
    case "artifact_ready":
      return { ...message, artifacts: [...(message.artifacts ?? []), event.data] };
    case "error":
      const failure = publicFailure(
        event.data.code,
        event.data.error,
        event.data.retryable ?? true
      );
      if (event.data.request_id) failure.reference = event.data.request_id;
      return {
        ...message,
        status: "error",
        error: failure.message,
        failure,
        errorCode: event.data.code,
        retryable: failure.retryable,
        recovery: undefined,
      };
    case "done":
      return {
        ...message,
        completionWarning: event.data.completion_warning,
        content:
          message.status === "error" && !event.data.full_text
            ? message.content
            : (event.data.full_text ?? message.content),
        recovery: undefined,
        status: message.status === "error" ? "error" : "complete",
      };
    default:
      return message;
  }
}

export function finishChatMessage(message: ChatMessageView, aborted: boolean): ChatMessageView {
  if (message.status !== "running") return message;
  return aborted
    ? { ...message, status: "cancelled" }
    : {
        ...message,
        status: "error",
        error: publicFailure("CONNECTION_ENDED").message,
        failure: publicFailure("CONNECTION_ENDED"),
        retryable: true,
        recovery: undefined,
      };
}

/** Response images never initiate network requests; links accept web URLs only. */
export function safeChatLink(href: string | null | undefined): string | undefined {
  if (!href) return undefined;
  try {
    const url = new URL(href);
    return url.protocol === "https:" || url.protocol === "http:" ? url.href : undefined;
  } catch {
    return undefined;
  }
}

/** An assistant-written URL is clickable only when this reply has retrieved that source. */
export function chatCitationLink(
  href: string | undefined,
  citations: readonly CitationItem[] = []
): string | undefined {
  const url = safeChatLink(href);
  if (
    url &&
    citations.some((item) => item.source_type === "web" && safeChatLink(item.url) === url)
  ) {
    return url;
  }
  return undefined;
}
