"use client";
import { useId, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { MoreHorizontal, Search, SquarePen } from "lucide-react";
import { destinations, isCurrentDestination } from "./navigation";
import { useDashboard, useRecentChats } from "./dashboard-data";
import { ArchivedChats } from "@/components/chat/session-menu";
import { useChatDraft } from "./chat-draft";
import type { ChatSessionSummary } from "@/lib/chat-sessions";
import { chatSessionUrl, newChatUrl } from "@/lib/chat-navigation";
import { ConversationHistoryRow } from "./conversation-history-row";

export function SidebarLinks({
  close,
  openSearch,
  mobile = false,
}: {
  mobile?: boolean;
  close: () => void;
  openSearch: () => void;
}): React.ReactElement {
  const pathname = usePathname();
  const { startNewChat } = useChatDraft();
  const recentTitle = useId();
  const pinnedTitle = useId();
  const { chats, loading, error } = useRecentChats();
  const { reload } = useDashboard();
  const [expanded, setExpanded] = useState(false);
  const [pressed, setPressed] = useState<{ href: string; pathname: string } | null>(null);
  function press(href: string): void {
    if (mobile) setPressed({ href, pathname });
  }
  const pinned = chats.filter((chat) => chat.is_pinned);
  const recent = chats.filter((chat) => !chat.is_pinned);
  const chatRow = (chat: ChatSessionSummary) => (
    <ConversationHistoryRow
      key={chat.id}
      chat={chat}
      href={chatSessionUrl(chat.id, Boolean(mobile))}
      onChoose={() => {
        close();
        if (mobile)
          window.dispatchEvent(new CustomEvent("pansgpt-open-chat", { detail: { id: chat.id } }));
      }}
    />
  );
  return (
    <div className="reference-sidebar">
      <div className="shell-links">
        {destinations
          .filter((item) => !["/app/chat", "/app/notes", "/app/focus"].includes(item.href))
          .map(({ href, label, icon: Icon }) => {
            const target = href;
            const active = isCurrentDestination(pathname, href);
            return (
              <Link
                key={href}
                href={target}
                className="shell-nav-link shell-touch-feedback"
                aria-label={label}
                aria-current={active ? "page" : undefined}
                data-pressed={mobile && pressed?.pathname === pathname && pressed.href === target}
                onPointerDown={() => press(target)}
                onTouchStart={() => press(target)}
                onTouchCancel={() => setPressed(null)}
                onPointerCancel={() => setPressed(null)}
                onPointerLeave={() => setPressed(null)}
                onBlur={() => setPressed(null)}
                onClick={() => {
                  press(target);
                  close();
                }}
              >
                <Icon size={19} aria-hidden="true" />
                <span>{label}</span>
              </Link>
            );
          })}
      </div>
      <div className="shell-new-chat-section">
        <Link
          href={newChatUrl(Boolean(mobile))}
          className="shell-nav-link shell-new-chat shell-touch-feedback"
          aria-label="New chat"
          data-pressed={
            mobile && pressed?.pathname === pathname && pressed.href === newChatUrl(true)
          }
          onPointerDown={() => press(newChatUrl(Boolean(mobile)))}
          onTouchStart={() => press(newChatUrl(Boolean(mobile)))}
          onTouchCancel={() => setPressed(null)}
          onPointerCancel={() => setPressed(null)}
          onPointerLeave={() => setPressed(null)}
          onBlur={() => setPressed(null)}
          onClick={() => {
            press(newChatUrl(Boolean(mobile)));
            startNewChat();
            close();
            if (mobile) {
              window.dispatchEvent(new CustomEvent("pansgpt-open-chat", { detail: { id: null } }));
            }
          }}
        >
          <SquarePen size={19} aria-hidden="true" />
          <span>New chat</span>
        </Link>
      </div>
      <section className="shell-sidebar-group shell-chat-history" aria-labelledby={recentTitle}>
        <div className="shell-recent-heading">
          <h2 id={recentTitle}>Recent chats</h2>
          <ArchivedChats onNavigate={close} />
          <button
            aria-label="Quick search"
            onClick={() => {
              close();
              openSearch();
            }}
          >
            <Search size={16} aria-hidden="true" />
          </button>
        </div>
        <div className="shell-chat-list" role="region" aria-label="Chat history" tabIndex={0}>
          {!!pinned.length && (
            <section className="shell-pinned-chats" aria-labelledby={pinnedTitle}>
              <h2 id={pinnedTitle}>Pinned</h2>
              {pinned.map(chatRow)}
            </section>
          )}
          {loading ? (
            <p className="shell-sidebar-hint">Loading chats…</p>
          ) : error ? (
            <>
              <p className="shell-sidebar-hint">Chat history is unavailable.</p>
              <button className="shell-history-more" onClick={reload}>
                Try again
              </button>
            </>
          ) : chats.length ? (
            recent.slice(0, expanded ? 30 : 6).map(chatRow)
          ) : (
            <p className="shell-sidebar-hint">No chats yet.</p>
          )}
          {!loading && !error && recent.length > 6 && (
            <button
              className="shell-history-more"
              onClick={() => {
                setExpanded((value) => !value);
              }}
            >
              <MoreHorizontal size={18} aria-hidden="true" />
              <span>{expanded ? "Less" : "More"}</span>
            </button>
          )}
        </div>
      </section>
    </div>
  );
}
