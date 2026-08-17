interface Node {
  key: string;
  label: string;
  online: boolean;
}

export default function AgentConstellation({ nodes, size = 260 }: { nodes: Node[]; size?: number }) {
  const center = size / 2;
  const radius = size * 0.38;
  const hubRadius = size * 0.09;

  const positioned = nodes.map((node, i) => {
    const angle = (i / nodes.length) * Math.PI * 2 - Math.PI / 2;
    const x = center + radius * Math.cos(angle);
    const y = center + radius * Math.sin(angle);
    const labelX = center + (radius + 22) * Math.cos(angle);
    const labelY = center + (radius + 22) * Math.sin(angle);
    return { ...node, x, y, labelX, labelY, angle };
  });

  return (
    <svg
      width={size}
      height={size}
      viewBox={`0 0 ${size} ${size}`}
      role="img"
      aria-label={`Agent network: ${nodes.filter((n) => n.online).length} of ${nodes.length} agents online, radiating from the central Jarvis hub`}
    >
      <defs>
        <radialGradient id="hub-glow" cx="50%" cy="50%" r="50%">
          <stop offset="0%" stopColor="var(--accent)" stopOpacity="0.5" />
          <stop offset="100%" stopColor="var(--accent)" stopOpacity="0" />
        </radialGradient>
      </defs>

      {positioned.map((node) => (
        <line
          key={`line-${node.key}`}
          x1={center}
          y1={center}
          x2={node.x}
          y2={node.y}
          stroke={node.online ? "var(--accent)" : "var(--border-bright)"}
          strokeWidth={node.online ? 1.1 : 0.8}
          strokeOpacity={node.online ? 0.55 : 0.3}
          strokeDasharray={node.online ? undefined : "3 3"}
        />
      ))}

      <circle cx={center} cy={center} r={radius * 0.65} fill="url(#hub-glow)" />
      <circle cx={center} cy={center} r={hubRadius} fill="var(--surface-2)" stroke="var(--accent)" strokeWidth="1.5" />
      <text x={center} y={center + 4} textAnchor="middle" fontSize="11" fill="var(--accent)" fontWeight="700">
        J
      </text>

      {positioned.map((node) => (
        <g key={node.key}>
          <circle
            cx={node.x}
            cy={node.y}
            r={4}
            fill={node.online ? "var(--good)" : "var(--border-bright)"}
            stroke={node.online ? "var(--good)" : "none"}
            strokeOpacity="0.4"
            strokeWidth="4"
          />
          <text
            x={node.labelX}
            y={node.labelY}
            textAnchor={Math.cos(node.angle) > 0.3 ? "start" : Math.cos(node.angle) < -0.3 ? "end" : "middle"}
            dominantBaseline="middle"
            fontSize="8.5"
            fill={node.online ? "var(--text-dim)" : "var(--border-bright)"}
          >
            {node.label}
          </text>
        </g>
      ))}
    </svg>
  );
}
