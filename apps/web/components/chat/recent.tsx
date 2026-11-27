"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { BookOpen, ChevronRight, MessageCircle, MoreHorizontal } from "lucide-react";
import { useDashboard, useRecentChats } from "@/components/shell/dashboard-data";
import { chatSessionUrl } from "@/lib/chat-navigation";

type RecentItem = {
  id: string;
  title: string;
  kind: "Chat" | "Library";
  detail: string;
  href: string;
};
export function ChatRecent(): React.ReactElement {
  const router = useRouter();
  const documents = useDashboard();
  const history = useRecentChats();
  const [expanded, setExpanded] = useState(false);
  const isMobile = typeof window !== "undefined" && window.matchMedia("(max-width: 860px)").matches;
  const items: RecentItem[] = [
    ...history.chats.map<RecentItem>((chat) => ({
      id: chat.id,
      title: chat.title || "Untitled chat",
      kind: "Chat",
      detail: "Saved conversation",
      href: chatSessionUrl(chat.id, isMobile),
    })),
    ...documents.recent.map<RecentItem>((document) => ({
      id: document.documents.id,
      title: document.documents.title,
      kind: "Library",
      detail: new Date(document.updated_at).toLocaleDateString(undefined, {
        month: "short",
        day: "numeric",
      }),
      href: `/app/library?q=${encodeURIComponent(document.documents.title)}`,
    })),
  ];
  const loading = documents.loading || history.loading;
  const error = documents.recentError || history.error;
  return (
    <section className="study-chat-recent" aria-labelledby="chat-recent-title">
      <header>
        <h2 id="chat-recent-title">Recent</h2>
        {items.length > 4 && (
          <button onClick={() => setExpanded((value) => !value)}>
            {expanded ? "Show less" : "See all"}
            <ChevronRight size={16} aria-hidden="true" />
          </button>
        )}
      </header>
      {loading ? (
        <p role="status">Loading recent activity…</p>
      ) : (
        <>
          {error && (
            <p className="study-chat-recent-error" role="alert">
              Some recent activity couldn&apos;t be loaded.{" "}
              <button onClick={documents.reload}>Try again</button>
            </p>
          )}
          <div className="study-chat-recent-grid">
            {items.slice(0, expanded ? items.length : 4).map((item) => {
              const Icon = item.kind === "Chat" ? MessageCircle : BookOpen;
              return (
                <button
                  key={item.id}
                  className="study-chat-recent-card"
                  onClick={() => {
                    router.push(item.href);
                    if (item.kind === "Chat" && isMobile) {
                      window.dispatchEvent(
                        new CustomEvent("pansgpt-open-chat", { detail: { id: item.id } })
                      );
                    }
                  }}
                >
                  <span className="study-chat-recent-icon" data-kind={item.kind}>
                    <Icon size={25} aria-hidden="true" />
                  </span>
                  <span className="study-chat-recent-copy">
                    <strong>{item.title}</strong>
                    <small>
                      {item.kind} · {item.detail}
                    </small>
                  </span>
                  <MoreHorizontal size={16} className="study-chat-recent-more" aria-hidden="true" />
                </button>
              );
            })}
          </div>
          {!error && !items.length && <p>Your chats and opened documents will appear here.</p>}
        </>
      )}
    </section>
  );
}
