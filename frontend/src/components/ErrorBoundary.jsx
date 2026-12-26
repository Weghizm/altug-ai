import React from 'react';

// Bir bölümdeki çizim hatası bütün sayfayı boş bırakmasın.
export default class ErrorBoundary extends React.Component {
  state = { failed: false };

  static getDerivedStateFromError() {
    return { failed: true };
  }

  render() {
    if (!this.state.failed) return this.props.children;
    return (
      <div role="alert" className="rounded-2xl border border-rose-800 bg-rose-950/40 p-6 text-center text-sm text-rose-200">
        <p>Bu bölüm gösterilemedi.</p>
        <button type="button" onClick={() => this.setState({ failed: false })}
          className="mt-3 px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-xs font-bold text-slate-100">
          Yeniden aç
        </button>
      </div>
    );
  }
}
