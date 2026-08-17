export default function HomeAutomationSection() {
  return (
    <div className="section">
      <div className="section-header">
        <h1>Home Automation</h1>
      </div>
      <div className="panel not-configured-panel">
        <div className="not-configured-icon">🏠</div>
        <h2>Not configured yet</h2>
        <p className="dim">
          AC, air purifier, and lights control via Alexa + AWS IoT Core is planned but deliberately
          deferred — the smart-plug and device side needs to be worked out before this is built.
        </p>
      </div>
    </div>
  );
}
