import { CameraView } from './Camera';
import { FileList, FileResult } from './Files';
import { LiveCameras } from './Live';

/** Live cameras, photos and videos: one section, judged by the same model with the same rules. */
export default function Monitoring({ tab, id }: { tab?: string; id?: string }) {
  if (tab === 'photos' || tab === 'videos') return id ? <FileResult key={id} id={id} /> : <FileList key={tab} kind={tab === 'photos' ? 'image' : 'video'} />;
  return id ? <CameraView key={id} id={Number(id)} /> : <LiveCameras />;
}
