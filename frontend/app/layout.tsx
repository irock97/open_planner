import "./globals.css";

export const metadata = {
  title: "Personal Daily Assistant",
  description: "Personal daily assistant dashboard"
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="zh-CN">
      <body>{children}</body>
    </html>
  );
}
