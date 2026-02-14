import { useMemo, useRef, useState } from 'react';

interface ReportCreateCardProps {
  onCreate: (
    payload: {
      is_anonymous: boolean;
      program_name: string;
      abuser_first_name: string;
      abuser_last_name: string;
      child_first_name: string;
      child_last_name: string;
      incident_type: string;
      urgency: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
      description: string;
      child_pseudo_code?: string;
    },
    attachments: File[]
  ) => Promise<void>;
}

const INCIDENT_OPTIONS = [
  'SANTE',
  'COMPORTEMENT',
  'VIOLENCE',
  'MALTRAITANCE',
  'CONFLIT',
  'AUTRE',
] as const;

export function ReportCreateCard({ onCreate }: ReportCreateCardProps) {
  const [isAnonymous, setIsAnonymous] = useState(false);
  const [programName, setProgramName] = useState('Village SOS Tunis');
  const [abuserFirstName, setAbuserFirstName] = useState('Inconnu');
  const [abuserLastName, setAbuserLastName] = useState('Inconnu');
  const [childFirstName, setChildFirstName] = useState('');
  const [childLastName, setChildLastName] = useState('');
  const [incidentType, setIncidentType] = useState<(typeof INCIDENT_OPTIONS)[number]>('VIOLENCE');
  const [urgency, setUrgency] = useState<'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL'>('HIGH');
  const [description, setDescription] = useState('Description factuelle de l incident.');
  const [childCode, setChildCode] = useState('');
  const [attachments, setAttachments] = useState<File[]>([]);
  const [loading, setLoading] = useState(false);
  const [recording, setRecording] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const chunksRef = useRef<BlobPart[]>([]);

  const acceptedTypes = useMemo(() => 'image/*,video/*,audio/*', []);

  const addFiles = (files: FileList | null) => {
    if (!files || files.length === 0) return;
    const list = Array.from(files);
    setAttachments((prev) => [...prev, ...list]);
  };

  const removeAttachment = (index: number) => {
    setAttachments((prev) => prev.filter((_, idx) => idx !== index));
  };

  const startRecording = async () => {
    setError(null);
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      setError('Enregistrement audio non supporte sur ce navigateur.');
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;
      chunksRef.current = [];
      const options = MediaRecorder.isTypeSupported('audio/webm') ? { mimeType: 'audio/webm' } : undefined;
      const recorder = options ? new MediaRecorder(stream, options) : new MediaRecorder(stream);
      mediaRecorderRef.current = recorder;

      recorder.ondataavailable = (event: BlobEvent) => {
        if (event.data.size > 0) {
          chunksRef.current.push(event.data);
        }
      };

      recorder.onstop = () => {
        const mime = recorder.mimeType || 'audio/webm';
        const extension = mime.includes('ogg') ? 'ogg' : 'webm';
        const blob = new Blob(chunksRef.current, { type: mime });
        const file = new File([blob], `record-${Date.now()}.${extension}`, { type: mime });
        setAttachments((prev) => [...prev, file]);
        if (streamRef.current) {
          streamRef.current.getTracks().forEach((track) => track.stop());
        }
        streamRef.current = null;
      };

      recorder.start();
      setRecording(true);
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Impossible de demarrer lenregistrement.';
      setError(message);
    }
  };

  const stopRecording = () => {
    const recorder = mediaRecorderRef.current;
    if (!recorder) return;
    recorder.stop();
    setRecording(false);
  };

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    setError(null);
    if (!childFirstName || !childLastName) {
      setError('Nom et prenom de lenfant sont requis.');
      return;
    }

    setLoading(true);
    try {
      await onCreate(
        {
          is_anonymous: isAnonymous,
          program_name: programName,
          abuser_first_name: abuserFirstName,
          abuser_last_name: abuserLastName,
          child_first_name: childFirstName,
          child_last_name: childLastName,
          incident_type: incidentType,
          urgency,
          description,
          child_pseudo_code: childCode || undefined,
        },
        attachments
      );

      setDescription('');
      setAttachments([]);
      setChildCode('');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Echec creation du signalement.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <form className="card" onSubmit={submit}>
      <h2>Nouveau signalement (Declarant)</h2>

      <div className="grid-two">
        <label>
          Anonyme
          <select value={isAnonymous ? 'YES' : 'NO'} onChange={(e) => setIsAnonymous(e.target.value === 'YES')}>
            <option value="NO">Non</option>
            <option value="YES">Oui</option>
          </select>
        </label>

        <label>
          Programme (village)
          <input value={programName} onChange={(e) => setProgramName(e.target.value)} required />
        </label>
      </div>

      <div className="grid-two">
        <label>
          Nom abuseur
          <input value={abuserLastName} onChange={(e) => setAbuserLastName(e.target.value)} required />
        </label>
        <label>
          Prenom abuseur
          <input value={abuserFirstName} onChange={(e) => setAbuserFirstName(e.target.value)} required />
        </label>
      </div>

      <div className="grid-two">
        <label>
          Nom enfant
          <input value={childLastName} onChange={(e) => setChildLastName(e.target.value)} required />
        </label>
        <label>
          Prenom enfant
          <input value={childFirstName} onChange={(e) => setChildFirstName(e.target.value)} required />
        </label>
      </div>

      <div className="grid-two">
        <label>
          Type incident
          <select value={incidentType} onChange={(e) => setIncidentType(e.target.value as (typeof INCIDENT_OPTIONS)[number])}>
            {INCIDENT_OPTIONS.map((item) => (
              <option key={item} value={item}>
                {item}
              </option>
            ))}
          </select>
        </label>

        <label>
          Urgence
          <select value={urgency} onChange={(e) => setUrgency(e.target.value as typeof urgency)}>
            <option value="LOW">LOW</option>
            <option value="MEDIUM">MEDIUM</option>
            <option value="HIGH">HIGH</option>
            <option value="CRITICAL">CRITICAL</option>
          </select>
        </label>
      </div>

      <label>
        Code enfant (optionnel)
        <input value={childCode} onChange={(e) => setChildCode(e.target.value)} placeholder="ENF-2026-00034" />
      </label>

      <label>
        Champ libre
        <textarea rows={6} value={description} onChange={(e) => setDescription(e.target.value)} required />
      </label>

      <label>
        Pieces jointes (photo / audio / video)
        <input type="file" accept={acceptedTypes} multiple onChange={(e) => addFiles(e.target.files)} />
      </label>

      <div className="actions-grid">
        {!recording ? (
          <button type="button" onClick={startRecording}>
            Recorder audio
          </button>
        ) : (
          <button type="button" onClick={stopRecording}>
            Stop recording
          </button>
        )}
      </div>

      {attachments.length > 0 ? (
        <div className="card" style={{ padding: '0.7rem' }}>
          <h3>Fichiers ajoutes</h3>
          <div className="notif-list">
            {attachments.map((file, index) => (
              <div key={`${file.name}-${index}`} className="notif-item">
                <strong>{file.name}</strong>
                <span>{Math.round(file.size / 1024)} KB</span>
                <button type="button" onClick={() => removeAttachment(index)}>
                  Retirer
                </button>
              </div>
            ))}
          </div>
        </div>
      ) : null}

      {error ? <div className="error">{error}</div> : null}
      <button disabled={loading}>{loading ? 'Envoi...' : 'Envoyer signalement'}</button>
    </form>
  );
}
