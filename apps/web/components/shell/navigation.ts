import { BookOpen, Home, MessageSquare, ClipboardList } from "lucide-react";

export const destinations = [
  { href: "/app", label: "Home", icon: Home, description: "Your study workspace" },
  {
    href: "/app/library",
    label: "Library",
    icon: BookOpen,
    description: "Course materials and documents",
  },
  {
    href: "/app/chat",
    label: "Chat",
    icon: MessageSquare,
    description: "Ask PansGPT a study question",
  },
  { href: "/app/quiz", label: "Quiz", icon: ClipboardList, description: "Practice and revision" },
] as const;

export function isCurrentDestination(pathname: string, href: string): boolean {
  return href === "/app" ? pathname === href : pathname === href || pathname.startsWith(href + "/");
}
