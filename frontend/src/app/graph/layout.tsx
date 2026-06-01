// Graph page gets its own layout — dark, full-screen, no padding
export default function GraphLayout({ children }: { children: React.ReactNode }) {
  return <div className="flex-1 overflow-hidden">{children}</div>;
}
