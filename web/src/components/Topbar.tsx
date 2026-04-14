export default function Topbar() {
  return (
    <header className="sticky top-0 z-10 border-b border-line bg-bg0/80 backdrop-blur">
      <div className="flex items-center justify-between px-6 py-3">
        <div>
          <div className="text-base font-semibold">每日研究总览</div>
          <div className="mt-1 text-xs text-text3">10 秒看清今天该看什么</div>
        </div>
        <div className="flex items-center gap-2">
          <button className="h-10 rounded-md border border-line bg-bg1 px-3 text-sm text-text2 hover:text-text1">搜索</button>
          <button className="h-10 rounded-md border border-line bg-bg1 px-3 text-sm text-text2 hover:text-text1">刷新</button>
          <button className="h-10 rounded-md border border-line bg-bg1 px-3 text-sm text-text2 hover:text-text1">历史</button>
          <button className="h-10 rounded-md border border-line bg-bg1 px-3 text-sm text-text2 hover:text-text1">服务状态</button>
          <button className="h-10 rounded-md border border-line bg-bg1 px-3 text-sm text-text2 hover:text-text1">更多</button>
        </div>
      </div>
    </header>
  );
}
