const SPARKLES = [
  [8, 14, 0], [21, 68, 1.2], [34, 32, 2.1], [47, 86, 0.6], [61, 20, 1.8],
  [73, 58, 2.7], [87, 36, 0.9], [93, 80, 1.5], [14, 46, 3.1], [55, 48, 2.4],
]

/** Decorative white-and-gold canvas matching the supplied interface handoff. */
export default function BackgroundDecor() {
  return (
    <div aria-hidden="true" className="site-decor">
      <div className="bg-beams" />
      <div className="bg-dots" />
      <div className="site-orb site-orb-left" />
      <div className="site-orb site-orb-right" />
      <div className="site-orb site-orb-bottom" />
      {SPARKLES.map(([left, top, delay], index) => (
        <span
          className="twinkle"
          key={index}
          style={{ left: `${left}%`, top: `${top}%`, animationDelay: `${delay}s` }}
        />
      ))}
    </div>
  )
}
