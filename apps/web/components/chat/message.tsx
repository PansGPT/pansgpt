"use client";

import { useEffect, useRef, useState } from "react";
import {
  ActionBarPrimitive,
  BranchPickerPrimitive,
  MessagePrimitive,
  getExternalStoreMessages,
  useAuiState,
  type ToolCallMessagePartComponent,
} from "@assistant-ui/react";
import {
  MarkdownTextPrimitive,
  type MarkdownTextPrimitiveProps,
  type CodeHeaderProps,
  type SyntaxHighlighterProps,
} from "@assistant-ui/react-markdown";
import type { ChatMessageView } from "@pansgpt/types";
import { Tooltip } from "@pansgpt/ui/shell";
import remarkGfm from "remark-gfm";
import remarkMath from "remark-math";
import rehypeKatex from "rehype-katex";
import {
  Copy,
  Check,
  BookOpen,
  ChevronLeft,
  ChevronRight,
  Pencil,
  RotateCcw,
  ThumbsUp,
  ThumbsDown,
} from "lucide-react";
import { ArtifactRenderer } from "@/components/artifacts/ArtifactRenderer";
import { externalSourceUrl } from "@/lib/sse-parser";
import { chatCitationLink, documentSources } from "@/lib/chat-message";
import { useChatActions } from "./actions-context";
import "katex/dist/katex.min.css";
import { ThinkingStatus } from "./motion";
import { MessageContextTags } from "./message-context";
import { thinkingHeading } from "@/lib/chat-message";
import { ChatAttachment, LibraryAttachment } from "./attachment";
import { ChatError } from "./connection-notice";
import { ToolActivity } from "./tool-activity";
import { DiagramView } from "@/components/artifacts/DiagramView";

function useOriginalMessage(): ChatMessageView | undefined {
  return useAuiState((state) => getExternalStoreMessages<ChatMessageView>(state.message)[0]);
}

function CodeHeader({ language, code }: CodeHeaderProps): React.ReactElement {
  const [copied, setCopied] = useState(false);
  const [failed, setFailed] = useState(false);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  useEffect(
    () => () => {
      if (timer.current) clearTimeout(timer.current);
    },
    []
  );
  return (
    <div className="study-chat-code-header">
      <span>{language || "Code"}</span>
      <button
        type="button"
        aria-label="Copy code"
        onClick={() => {
          if (!navigator.clipboard?.writeText) {
            setFailed(true);
            return;
          }
          void navigator.clipboard
            .writeText(code)
            .then(() => {
              setCopied(true);
              setFailed(false);
              if (timer.current) clearTimeout(timer.current);
              timer.current = setTimeout(() => setCopied(false), 2000);
            })
            .catch(() => setFailed(true));
        }}
      >
        {copied ? <Check size={14} /> : <Copy size={14} />}
        {copied ? "Copied" : "Copy"}
      </button>
      {failed && <span role="status">Select the code and copy it manually.</span>}
    </div>
  );
}

const remarkPlugins = [remarkGfm, remarkMath];
const rehypePlugins = [rehypeKatex];

const markdownComponents: NonNullable<MarkdownTextPrimitiveProps["components"]> = {
  CodeHeader,
  a: function CitationLink({ href, children }) {
    const message = useOriginalMessage();
    const sourceUrl = chatCitationLink(href, message?.citations);
    return sourceUrl ? (
      <a href={sourceUrl} target="_blank" rel="noopener noreferrer">
        {children}
      </a>
    ) : (
      <span>{children}</span>
    );
  },
  img: ({ alt }) => (
    <span className="study-chat-image-placeholder">
      {alt || "Image"} (image preview unavailable)
    </span>
  ),
};

function MarkdownDiagram({ code }: SyntaxHighlighterProps): React.ReactElement {
  const running = useAuiState((state) => state.message.status?.type === "running");
  return <DiagramView code={code} pending={running} />;
}
const diagramComponents = { mermaid: { SyntaxHighlighter: MarkdownDiagram } };
function ChatMarkdown(): React.ReactElement {
  return (
    <MarkdownTextPrimitive
      className="study-chat-markdown"
      remarkPlugins={remarkPlugins}
      rehypePlugins={rehypePlugins}
      components={markdownComponents}
      componentsByLanguage={diagramComponents}
      smooth
      defer
    />
  );
}

// Execution stays in FastAPI; the live activity line owns public waiting status.
const ChatTool: ToolCallMessagePartComponent = () => null;

function MessageExtras(): React.ReactElement | null {
  const message = useOriginalMessage();
  const { onCitation, hideSources } = useChatActions();
  if (!message) return null;
  return (
    <>
      <ToolActivity tools={message.tools} running={message.status === "running"} />
      {message.artifacts?.map((artifact, index) => (
        <div className="study-chat-artifact" key={`${artifact.skill_name}:${index}`}>
          <ArtifactRenderer artifact={artifact} />
        </div>
      ))}
      {!hideSources && !!message.citations?.length && (
        <div className="study-chat-sources">
          <span>
            <BookOpen size={13} aria-hidden="true" />
            Sources
          </span>
          <div>
            {documentSources(message.citations, !!onCitation).map((citation, index) => {
              const url = externalSourceUrl(citation);
              return url ? (
                <a
                  key={index}
                  href={url}
                  title={citation.snippet}
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  {citation.title} — Web source
                </a>
              ) : onCitation && citation.document_id && citation.page_start ? (
                <button
                  key={index}
                  type="button"
                  title={citation.snippet}
                  onClick={() => onCitation(citation)}
                >
                  {citation.title} · p. {citation.page_start}
                </button>
              ) : (
                <span key={index} title={citation.snippet}>
                  {citation.source_type === "attachment"
                    ? `Upload: ${citation.title}`
                    : citation.title}
                </span>
              );
            })}
          </div>
        </div>
      )}
    </>
  );
}

function CopyAction(): React.ReactElement {
  const copied = useAuiState((state) => state.message.isCopied);
  const message = useOriginalMessage();
  const busy = useAuiState((state) => state.thread.isRunning || state.thread.isLoading);
  const { feedbackPending } = useChatActions();
  const savingFeedback = !!message && feedbackPending.has(message.id);
  return (
    <ActionBarPrimitive.Root
      className="study-chat-actions"
      hideWhenRunning={message?.role !== "user"}
      autohide="never"
    >
      <Tooltip content={copied ? "Copied" : "Copy message"}>
        <ActionBarPrimitive.Copy aria-label="Copy message">
          {copied ? <Check size={15} aria-hidden="true" /> : <Copy size={15} aria-hidden="true" />}
          <span className="p-sr-only">{copied ? "Copied" : "Copy"}</span>
        </ActionBarPrimitive.Copy>
      </Tooltip>
      {message?.role === "user" && (
        <Tooltip content="Edit question">
          <ActionBarPrimitive.Edit aria-label="Edit question" disabled={busy || !message.isSaved}>
            <Pencil size={15} />
          </ActionBarPrimitive.Edit>
        </Tooltip>
      )}
      {message?.isSaved && message.role === "assistant" && (
        <>
          <Tooltip content="Generate another answer">
            <ActionBarPrimitive.Reload aria-label="Regenerate response" disabled={busy}>
              <RotateCcw size={15} />
            </ActionBarPrimitive.Reload>
          </Tooltip>
          {/* Native actions dispatch feedback; pressed state follows the saved API result. */}
          <Tooltip content="Helpful">
            <ActionBarPrimitive.FeedbackPositive
              aria-label="Helpful response"
              aria-pressed={message.feedback === "positive"}
              data-submitted={message.feedback === "positive" ? "true" : undefined}
              disabled={busy || savingFeedback}
            >
              <ThumbsUp size={15} />
            </ActionBarPrimitive.FeedbackPositive>
          </Tooltip>
          <Tooltip content="Unhelpful">
            <ActionBarPrimitive.FeedbackNegative
              aria-label="Unhelpful response"
              aria-pressed={message.feedback === "negative"}
              data-submitted={message.feedback === "negative" ? "true" : undefined}
              disabled={busy || savingFeedback}
            >
              <ThumbsDown size={15} />
            </ActionBarPrimitive.FeedbackNegative>
          </Tooltip>
        </>
      )}
      <BranchPickerPrimitive.Root className="study-chat-branches" hideWhenSingleBranch>
        <BranchPickerPrimitive.Previous aria-label="Previous branch" disabled={busy}>
          <ChevronLeft size={15} />
        </BranchPickerPrimitive.Previous>
        <span>
          <BranchPickerPrimitive.Number /> / <BranchPickerPrimitive.Count />
        </span>
        <BranchPickerPrimitive.Next aria-label="Next branch" disabled={busy}>
          <ChevronRight size={15} />
        </BranchPickerPrimitive.Next>
      </BranchPickerPrimitive.Root>
    </ActionBarPrimitive.Root>
  );
}

export function UserMessage(): React.ReactElement {
  return <UserMessageContent />;
}

export function UserMessageEditing(): React.ReactElement {
  return <UserMessageContent editing />;
}

function UserMessageContent({ editing = false }: { editing?: boolean }): React.ReactElement {
  const original = useOriginalMessage();
  const id = useAuiState((state) => state.message.id);
  return (
    <MessagePrimitive.Root
      className="study-chat-message aui-user-message-root"
      data-slot="aui_user-message-root"
      data-role="user"
      id={`chat-message-${id}`}
      tabIndex={-1}
    >
      <div className="study-chat-turn">
        <div className="study-chat-message-attachments">
          {original?.context?.library_document && (
            <LibraryAttachment source={original.context.library_document} />
          )}
          <MessagePrimitive.Attachments>{() => <ChatAttachment />}</MessagePrimitive.Attachments>
        </div>
        <div className="study-chat-bubble" data-role="user">
          <MessageContextTags context={original?.context} />
          <span className="study-chat-user-text">{original?.content}</span>
        </div>
      </div>
      {editing ? (
        <p className="study-chat-edit-branch-warning" role="note">
          Editing this message will restart the conversation from this point.
        </p>
      ) : (
        <CopyAction />
      )}
    </MessagePrimitive.Root>
  );
}

export function AssistantMessage(): React.ReactElement {
  const message = useOriginalMessage();
  const { retryMessage, online } = useChatActions();
  const running = useAuiState((state) => state.thread.isRunning);
  const waiting =
    message?.status === "running" &&
    (!!message.recovery ||
      !message.content ||
      message.tools?.some((tool) => tool.status === "running"));
  const statusLabel = message ? thinkingHeading(message) : undefined;
  const empty = !message?.content && !message?.artifacts?.length;
  return (
    <MessagePrimitive.Root
      className="study-chat-message aui-assistant-message-root"
      data-slot="aui_assistant-message-root"
      data-role="assistant"
      id={`chat-message-${message?.id}`}
      tabIndex={-1}
    >
      <div className="study-chat-turn">
        <div className="study-chat-bubble" data-role="assistant">
          {waiting && (
            <div className="study-chat-live-status">
              <ThinkingStatus label={statusLabel} />
              {(message?.recovery === "slow" || message?.delayed) && (
                <span className="study-chat-wait-hint" role="status">
                  This is taking longer than usual.
                </span>
              )}
            </div>
          )}
          <MessagePrimitive.Parts
            components={{
              Text: ChatMarkdown,
              tools: { Fallback: ChatTool },
            }}
          />
          {empty && message?.status !== "error" && message?.status !== "running" && (
            <p className="study-chat-response-state">
              {message?.status === "cancelled" ? "Response stopped." : "No response was returned."}
            </p>
          )}
          {message?.status === "error" && (
            <ChatError
              reference={message.failure?.reference}
              message={message.error || "The response could not be completed. Please try again."}
            >
              <div className="study-chat-recovery-actions">
                {message.retryable !== false && retryMessage && (
                  <button
                    type="button"
                    disabled={running || online === false}
                    onClick={() => void retryMessage(message.id)}
                  >
                    <RotateCcw size={14} /> Retry
                  </button>
                )}
                {message.failure?.action === "sign_in" && <a href="/login">Sign in again</a>}
                {message.failure?.action === "usage" && <a href="/usage">View usage</a>}
              </div>
            </ChatError>
          )}
          <MessageExtras />
          {message?.completionWarning === "additional_work_incomplete" && (
            <p className="study-chat-response-state" role="status">
              Your material is ready. The rest of the response couldn’t finish.
            </p>
          )}
          {message?.status === "cancelled" && !empty && (
            <p className="study-chat-response-state">Response stopped.</p>
          )}
        </div>
      </div>
      {!!message?.content && <CopyAction />}
    </MessagePrimitive.Root>
  );
}
