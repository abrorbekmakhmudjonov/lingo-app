// Recordings are not bundled into the app (they are ~95 MB). Each one is downloaded from the
// online store the first time the learner asks for it, saved on the phone, and played from
// there afterwards, also offline.
import { Directory, File, Paths } from 'expo-file-system';
import { Platform } from 'react-native';

import { AUDIO_BYTES } from './files';

/**
 * Public address (r2.dev) of the Cloudflare R2 bucket "nemis-tili-audio", which holds
 * mobile/assets/audio/*.mp3. Before a big public launch, consider a custom domain instead:
 * Cloudflare rate-limits r2.dev addresses.
 * Files live at `${AUDIO_BASE_URL}/${AUDIO_VERSION}/<id>.mp3`.
 */
export const AUDIO_BASE_URL = 'https://pub-15012c599e97425986596848624bceb9.r2.dev';
/** Bump (and upload into a new folder) whenever the recordings are regenerated. */
export const AUDIO_VERSION = 'v1';

// Created lazily: touching phone storage on the web build only logs warnings.
const audioDir = () => new Directory(Paths.document, 'audio', AUDIO_VERSION);

export const audioUrl = (id: string) => `${AUDIO_BASE_URL}/${AUDIO_VERSION}/${id}.mp3`;
export const audioFile = (id: string) => new File(audioDir(), `${id}.mp3`);
// The web build (only used for testing on the laptop) has no phone storage: it streams.
const WEB = Platform.OS === 'web';

export const isDownloaded = (id: string) => WEB || audioFile(id).exists;
/** Where the player reads a downloaded recording from. */
export const localAudioUri = (id: string) => (WEB ? audioUrl(id) : audioFile(id).uri);

/** Size for the download button, e.g. "0,5 MB". */
export function audioSizeLabel(id: string) {
  const mb = (AUDIO_BYTES[id] ?? 0) / (1024 * 1024);
  return `${mb.toFixed(1).replace('.', ',')} MB`;
}

/** Downloads one recording; resolves with the local file's URI. */
export async function downloadAudio(id: string): Promise<string> {
  if (WEB) return audioUrl(id);
  const target = audioFile(id);
  if (target.exists) return target.uri;
  const dir = audioDir();
  dir.create({ intermediates: true, idempotent: true });
  // Download to a temporary name first, so a broken download never looks finished.
  const part = new File(dir, `${id}.part`);
  if (part.exists) part.delete();
  await File.downloadFileAsync(audioUrl(id), part, { idempotent: true });
  part.move(target);
  return target.uri;
}
