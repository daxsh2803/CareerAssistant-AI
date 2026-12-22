
import React, { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import InterviewPractice from './InterviewPractice';
import { Target, FileText, MessagesSquare, Sparkles } from 'lucide-react';

type Obj = Record<string, any>;

/* Reusable AI response renderer */
function MarkdownResponse({ content }: { content: any }) {
    const text = String(content ?? '')
        .replace(/<br\s*\/?>/gi, '\n\n');

    return (
        <div className="studio-text markdown-content">
            <ReactMarkdown
                remarkPlugins={[remarkGfm]}
                components={{
                    h1: ({ children }) => (
                        <h1 className="md-h1">{children}</h1>
                    ),
                    h2: ({ children }) => (
                        <h2 className="md-h2">{children}</h2>
                    ),
                    h3: ({ children }) => (
                        <h3 className="md-h3">{children}</h3>
                    ),
                    p: ({ children }) => (
                        <p className="md-paragraph">{children}</p>
                    ),
                    ul: ({ children }) => (
                        <ul className="md-list">{children}</ul>
                    ),
                    ol: ({ children }) => (
                        <ol className="md-list">{children}</ol>
                    ),
                    li: ({ children }) => (
                        <li className="md-list-item">{children}</li>
                    ),
                    blockquote: ({ children }) => (
                        <blockquote className="md-quote">
                            {children}
                        </blockquote>
                    ),
                    table: ({ children }) => (
                        <div className="md-table-wrapper">
                            <table className="md-table">{children}</table>
                        </div>
                    ),
                    pre: ({ children }) => (
                        <pre className="md-code-block">{children}</pre>
                    ),
                    a: ({ children, href }) => (
                        <a
                            href={href}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="md-link"
                        >
                            {children}
                        </a>
                    ),
                    hr: () => <hr className="md-divider" />
                }}
            >
                {text}
            </ReactMarkdown>
        </div>
    );
}

export default function CareerStudio({
    cid,
    jobs,
    initialJob,
    initialTab,
    api
}: {
    cid: number;
    jobs: Obj[];
    initialJob: string;
    initialTab: string;
    api: (path: string, method?: string, body?: any) => Promise<any>;
}) {
    const [job, setJob] = useState(initialJob);
    const [tab, setTab] = useState(initialTab);
    const [result, setResult] = useState<Obj | null>(null);
    const [busy, setBusy] = useState(false);
    const [error, setError] = useState('');
    const [consent, setConsent] = useState(false);
    const [message, setMessage] = useState('');
    const [history, setHistory] = useState<Obj[]>([]);
    const [conversation, setConversation] = useState(() => crypto.randomUUID());
    const [compareIds, setCompareIds] = useState<string[]>([]);
    const [intent, setIntent] = useState('guidance');
    const [saved, setSaved] = useState('');

    const tabs = [
        ['gaps', 'Skill gaps', Target],
        ['materials', 'Application materials', FileText],
        ['interview', 'Interview prep', MessagesSquare],
        ['assistant', 'Career assistant', Sparkles]
    ] as const;

    const selected = jobs.find(j => j.job_id === job);

    async function run(action: string) {
        setBusy(true);
        setError('');

        try {
            const prompt = message;

            const v = await api('/m3/' + action, 'POST', {
                candidate_id: cid,
                job_id: job || null,
                job_ids: compareIds,
                message:
                    action === 'mock' && result?.text
                        ? `Previous question and feedback: ${result.text}\nStudent answer: ${prompt}`
                        : prompt,
                conversation_id: conversation,
                intent,
                consent
            });

            if (action === 'assistant') {
                setHistory(h => [
                    ...h,
                    { role: 'You', text: prompt },
                    { role: 'CareerAssistant-AI', ...v }
                ]);
                setMessage('');
            } else {
                setResult(v);

                if (action === 'mock') {
                    setMessage('');
                }
            }
        } catch (e) {
            setError(e instanceof Error ? e.message : String(e));
        } finally {
            setBusy(false);
        }
    }

    function download(name: string, text: string) {
        const url = URL.createObjectURL(
            new Blob([text], { type: 'text/plain;charset=utf-8' })
        );

        const a = document.createElement('a');
        a.href = url;
        a.download = name;
        a.click();

        setTimeout(() => URL.revokeObjectURL(url), 1000);
    }

    return (
        <section className="panel career-studio">

            {/* Markdown response styling - included in this file */}
            <style>{`
                .markdown-content {
                    font-size: 15px;
                    line-height: 1.8;
                    color: var(--text);
                    overflow-wrap: anywhere;
                    text-align: left;
                }

                .markdown-content > :first-child {
                    margin-top: 0;
                }

                .markdown-content > :last-child {
                    margin-bottom: 0;
                }

                .markdown-content .md-h1,
                .markdown-content .md-h2,
                .markdown-content .md-h3 {
                    color: var(--text);
                    line-height: 1.4;
                    font-weight: 700;
                    margin: 22px 0 10px;
                }

                .markdown-content .md-h1 {
                    font-size: 1.5rem;
                }

                .markdown-content .md-h2 {
                    font-size: 1.25rem;
                }

                .markdown-content .md-h3 {
                    font-size: 1.05rem;
                }

                .markdown-content .md-paragraph {
                    margin: 10px 0 15px;
                }

                .markdown-content .md-list {
                    padding-left: 25px;
                    margin: 10px 0 17px;
                }

                .markdown-content .md-list-item {
                    margin-bottom: 8px;
                    padding-left: 3px;
                }

                .markdown-content strong {
                    font-weight: 750;
                    color: var(--text);
                }

                .markdown-content em {
                    font-style: italic;
                }

                .markdown-content .md-divider {
                    border: 0;
                    border-top: 1px solid var(--line);
                    margin: 20px 0;
                }

                .markdown-content .md-quote {
                    border-left: 4px solid var(--teal);
                    padding: 10px 15px;
                    margin: 15px 0;
                    background: var(--teal-light);
                    border-radius: 5px;
                }

                .markdown-content .md-table-wrapper {
                    width: 100%;
                    overflow-x: auto;
                    margin: 16px 0;
                    border-radius: 8px;
                }

                .markdown-content .md-table {
                    width: 100%;
                    border-collapse: collapse;
                    min-width: 400px;
                    font-size: 14px;
                }

                .markdown-content .md-table th,
                .markdown-content .md-table td {
                    padding: 11px 13px;
                    border: 1px solid var(--line);
                    text-align: left;
                    vertical-align: top;
                }

                .markdown-content .md-table th {
                    background: var(--teal-light);
                    font-weight: 700;
                }

                .markdown-content .md-table tr:nth-child(even) {
                    background: var(--surface);
                }

                .markdown-content .md-code-block {
                    overflow-x: auto;
                    padding: 14px;
                    margin: 14px 0;
                    border: 1px solid var(--line);
                    border-radius: 8px;
                    background: var(--surface);
                    font-size: 13px;
                    line-height: 1.6;
                }

                .markdown-content code {
                    overflow-wrap: anywhere;
                    padding: 2px 5px;
                    border-radius: 4px;
                    background: var(--surface);
                }

                .markdown-content .md-code-block code {
                    padding: 0;
                    background: transparent;
                    overflow-wrap: normal;
                }

                .markdown-content .md-link {
                    color: var(--teal);
                    text-decoration: underline;
                }

                .markdown-content .md-link:hover {
                    opacity: 0.8;
                }
            `}</style>

            <div className="eyebrow">
                MILESTONE 03 / AI CAREER STUDIO
            </div>

            <h2>Build your next move</h2>

            <p>
                Turn your profile and role requirements into an actionable
                preparation plan.
            </p>

            <div className="studio-tabs">
                {tabs.map(([id, label, Icon]) => (
                    <button
                        key={id}
                        disabled={busy}
                        className={tab === id ? '' : 'secondary'}
                        onClick={() => {
                            setTab(id);
                            setResult(null);
                            setError('');
                            setMessage('');
                        }}
                    >
                        <Icon size={17} />
                        {label}
                    </button>
                ))}
            </div>

            <label>
                Selected opportunity

                <select
                    disabled={busy}
                    value={job}
                    onChange={e => {
                        setJob(e.target.value);
                        setResult(null);
                        setMessage('');
                    }}
                >
                    <option value="">Choose a role</option>

                    {jobs.map(j => (
                        <option key={j.job_id} value={j.job_id}>
                            {j.job_title} — {j.company}
                        </option>
                    ))}
                </select>
            </label>

            {selected && (
                <p className="provenance">
                    {selected.source_type === 'synthetic'
                        ? 'Fictional practice scenario — not a live vacancy'
                        : selected.source_verification_status}
                </p>
            )}

            {tab !== 'gaps' && (
                <label className="studio-consent">
                    <input
                        type="checkbox"
                        checked={consent}
                        onChange={e => setConsent(e.target.checked)}
                    />

                    Allow relevant profile and job context to be sent to
                    Groq for this session.
                </label>
            )}

            {error && (
                <div className="error" role="alert">
                    {error}
                </div>
            )}

            {busy && (
                <p role="status">
                    Generating your result…
                </p>
            )}

            {/* SKILL GAP ANALYSIS */}
            {tab === 'gaps' && (
                <>
                    <button
                        disabled={!job || busy}
                        onClick={() => run('gaps')}
                    >
                        Analyze skill gaps
                    </button>

                    {result && (
                        <>
                            <h3>
                                {result.match.score}% compatibility ·{' '}
                                {result.match.label}
                            </h3>

                            <p>{result.match.explanation}</p>

                            {result.gaps.length === 0 && (
                                <p>
                                    No gaps identified in the documented
                                    criteria. Review unspecified requirements
                                    separately.
                                </p>
                            )}

                            <div className="studio-grid">
                                {result.gaps.map((g: Obj, i: number) => (
                                    <article
                                        key={i}
                                        className="studio-gap"
                                    >
                                        <span className="provenance">
                                            {g.category}
                                        </span>

                                        <h3>{g.item}</h3>

                                        <p>
                                            <b>Evidence:</b> {g.evidence}
                                        </p>

                                        <p>
                                            <b>Why it matters:</b> {g.why}
                                        </p>

                                        <p>
                                            <b>Next step:</b>{' '}
                                            {g.recommendation}
                                        </p>
                                    </article>
                                ))}
                            </div>
                        </>
                    )}
                </>
            )}

            {/* APPLICATION MATERIALS */}
            {tab === 'materials' && (
                <>
                    <button
                        disabled={!job || !consent || busy}
                        onClick={() => run('materials')}
                    >
                        Generate tailored materials
                    </button>

                    {result && (
                        <>
                            <p>{result.notice}</p>

                            {[
                                ['resume', 'Tailored resume'],
                                ['cover_letter', 'Cover letter']
                            ].map(([k, label]) => (
                                <div key={k}>
                                    <h3>{label}</h3>

                                    <textarea
                                        rows={14}
                                        value={result[k]}
                                        onChange={e =>
                                            setResult({
                                                ...result,
                                                [k]: e.target.value
                                            })
                                        }
                                    />

                                    <button
                                        className="secondary"
                                        onClick={() =>
                                            download(k + '.txt', result[k])
                                        }
                                    >
                                        Download {label}
                                    </button>
                                </div>
                            ))}

                            <button
                                disabled={busy}
                                onClick={async () => {
                                    setBusy(true);
                                    setSaved('');

                                    try {
                                        await api('/m4/materials', 'POST', {
                                            candidate_id: cid,
                                            job_id: job,
                                            resume: result.resume,
                                            cover_letter: result.cover_letter
                                        });

                                        setSaved(
                                            'Materials attached. Open Application Tracker to review.'
                                        );
                                    } catch (e) {
                                        setError(String(e));
                                    } finally {
                                        setBusy(false);
                                    }
                                }}
                            >
                                Attach reviewed materials to tracker
                            </button>

                            {saved && (
                                <p role="status">{saved}</p>
                            )}

                            <h3>Suggested improvements</h3>

                            <MarkdownResponse
                                content={result.suggestions}
                            />
                        </>
                    )}
                </>
            )}

            {/* INTERVIEW PREPARATION */}
            {tab === 'interview' && (
                <>
                    <button
                        disabled={!job || !consent || busy}
                        onClick={() => run('interview')}
                    >
                        Generate preparation plan
                    </button>

                    {result && (
                        <MarkdownResponse content={result.text} />
                    )}

                    {job && (
                        <InterviewPractice
                            key={cid + ':' + job}
                            cid={cid}
                            job={job}
                            consent={consent}
                            api={api}
                        />
                    )}
                </>
            )}

            {/* AI CAREER ASSISTANT */}
            {tab === 'assistant' && (
                <>
                    <p>
                        Ask about suitable internships, compare opportunities
                        or request personalized preparation guidance.
                    </p>

                    <label>
                        Assistant task

                        <select
                            value={intent}
                            onChange={e => setIntent(e.target.value)}
                        >
                            <option value="guidance">
                                General guidance / comparison
                            </option>

                            <option value="gaps">
                                Analyze selected role gaps
                            </option>

                            <option value="materials">
                                Generate application materials
                            </option>

                            <option value="interview">
                                Generate interview plan
                            </option>
                        </select>
                    </label>

                    <label>
                        Additional roles to compare (optional)

                        <select
                            multiple
                            value={compareIds}
                            onChange={e =>
                                setCompareIds(
                                    Array.from(
                                        e.target.selectedOptions
                                    )
                                        .map(o => o.value)
                                        .slice(0, 5)
                                )
                            }
                        >
                            {jobs.map(j => (
                                <option
                                    key={j.job_id}
                                    value={j.job_id}
                                >
                                    {j.job_title} — {j.company}
                                </option>
                            ))}
                        </select>
                    </label>

                    <button
                        className="secondary"
                        disabled={busy}
                        onClick={() => {
                            setHistory([]);
                            setConversation(crypto.randomUUID());
                            setMessage('');
                        }}
                    >
                        New conversation
                    </button>

                    <div className="studio-chat">
                        {history.map((h, i) => (
                            <article
                                key={i}
                                className="studio-gap"
                            >
                                <b>{h.role}</b>

                                <MarkdownResponse content={h.text} />

                                {h.agent_output && (
                                    <details>
                                        <summary>Agent output</summary>

                                        <div className="studio-text">
                                            {typeof h.agent_output === 'string'
                                                ? h.agent_output
                                                : JSON.stringify(
                                                    h.agent_output,
                                                    null,
                                                    2
                                                )}
                                        </div>
                                    </details>
                                )}

                                {h.sources && (
                                    <details>
                                        <summary>
                                            Retrieved sources ·{' '}
                                            {h.retrieval_mode}
                                        </summary>

                                        {h.sources.map((s: Obj) => (
                                            <p key={s.job_id}>
                                                {s.title} — {s.company}{' '}
                                                ({s.source_type})
                                            </p>
                                        ))}
                                    </details>
                                )}
                            </article>
                        ))}
                    </div>

                    <form
                        onSubmit={e => {
                            e.preventDefault();
                            run('assistant');
                        }}
                    >
                        <textarea
                            rows={3}
                            value={message}
                            onChange={e => setMessage(e.target.value)}
                            placeholder="Which internship fits my skills best?"
                        />

                        <button
                            disabled={
                                !consent ||
                                busy ||
                                !message.trim() ||
                                (intent !== 'guidance' && !job)
                            }
                        >
                            Send message
                        </button>
                    </form>
                </>
            )}
        </section>
    );
}
