// L'interface n'a pas de lien souligné (US-037) : des boutons, ou des éléments
// éclairés au survol. Ce test échoue si `underline` revient dans le code.
const sources = import.meta.glob('../../src/**/*.{ts,tsx}', { query: '?raw', import: 'default', eager: true }) as Record<string, string>

describe("pas de lien souligné dans l'interface", () => {
  it('lit bien les sources', () => {
    expect(Object.keys(sources).length).toBeGreaterThan(50)
  })

  it('ne contient aucune classe underline', () => {
    const offenders = Object.entries(sources)
      .filter(([, text]) => /\bunderline\b/.test(text))
      .map(([path]) => path)
    expect(offenders).toEqual([])
  })
})
