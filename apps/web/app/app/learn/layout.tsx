import { notFound } from "next/navigation";
import type { ReactNode } from "react";
import { env } from "@/env";

export default function LearnPreviewLayout({
  children,
}: {
  children: ReactNode;
}): React.ReactElement {
  if (env.NEXT_PUBLIC_DEMO_MODE !== "true") notFound();
  return <>{children}</>;
}
