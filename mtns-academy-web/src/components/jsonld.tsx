/** Structured data.
 *
 * Emitted as a plain script tag rather than through a library: the payload is a
 * literal we build ourselves, and one `dangerouslySetInnerHTML` with a `<`
 * escape is smaller than a dependency.
 *
 * The escape matters. A course name containing `</script>` would otherwise
 * close the tag and turn the rest of the page into executable markup.
 */
export function JsonLd({ data }: { data: Record<string, unknown> | Record<string, unknown>[] }) {
  const json = JSON.stringify(data).replace(/</g, '\\u003c');
  return <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: json }} />;
}
