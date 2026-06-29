/**
 * Phase C — "Save look": capture the live AR view and persist it to the user's
 * try-on history via the existing backend endpoint POST /tryon/capture.
 *
 * The backend already stores the rendered image to S3 (or local fallback) and
 * records a TryOnHistory row, so the mobile app only has to send a captured
 * frame + the product id. Response shape is unchanged.
 *
 * Usage:
 *   const ref = useCanvasRef();           // from react-native-skia
 *   ...
 *   const img = ref.current?.makeImageSnapshot();
 *   const bytes = img?.encodeToBytes();   // PNG bytes
 *   await saveLook(API_BASE, token, productId, bytes);
 */

export async function saveLook(
  apiBase: string,
  token: string,
  productId: number,
  imageBytes: Uint8Array,
  fileName = 'tryon.jpg',
): Promise<{ ok: boolean; resultUrl?: string; error?: string }> {
  try {
    const form = new FormData();
    // POST /tryon/capture expects: product_id (query) + image_file (multipart).
    form.append('image_file', {
      uri: bytesToTempUri(imageBytes, fileName),
      name: fileName,
      type: 'image/jpeg',
    } as any);

    const res = await fetch(`${apiBase}/tryon/capture?product_id=${productId}`, {
      method: 'POST',
      headers: { Authorization: `Bearer ${token}` },
      body: form,
    });

    const data = await res.json();
    if (data?.status === 'success') {
      return { ok: true, resultUrl: data?.data?.tryon_image_url };
    }
    return { ok: false, error: data?.message ?? 'capture failed' };
  } catch (e: any) {
    return { ok: false, error: String(e?.message ?? e) };
  }
}

/**
 * RN can't append a raw Uint8Array to FormData directly; write the bytes to a
 * temp file (e.g. with react-native-fs / expo-file-system) and return its URI.
 * Implement using whichever filesystem lib your app already uses.
 */
function bytesToTempUri(_bytes: Uint8Array, _fileName: string): string {
  // TODO: write _bytes to cache dir and return the file:// URI.
  // Example (react-native-fs):
  //   const path = `${RNFS.CachesDirectoryPath}/${_fileName}`;
  //   await RNFS.writeFile(path, base64FromBytes(_bytes), 'base64');
  //   return `file://${path}`;
  throw new Error('bytesToTempUri: wire to your filesystem lib (RNFS/expo-file-system)');
}
