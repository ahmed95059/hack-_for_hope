interface NotificationsPanelProps {
  items: Array<{ id: number; type: string; payload: Record<string, unknown>; created_at: string }>;
}

export function NotificationsPanel({ items }: NotificationsPanelProps) {
  return (
    <section className="card">
      <h2>Notifications</h2>
      <div className="notif-list">
        {items.length === 0 ? <p>Aucune notification</p> : null}
        {items.map((item) => (
          <article key={item.id} className="notif-item">
            <strong>{item.type}</strong>
            <span>#{String(item.payload.report_id ?? '-')}</span>
            <small>{new Date(item.created_at).toLocaleString()}</small>
          </article>
        ))}
      </div>
    </section>
  );
}
