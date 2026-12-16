import type { ReactNode } from "react";

type AuthShellProps = {
  children: ReactNode;
  mode: "login" | "register";
};

export function AuthShell({ children, mode }: AuthShellProps) {
  return (
    <main className="auth-page">
      <div className={`auth-frame auth-frame-${mode}`}>
        <aside className="auth-aside" aria-label="Career Arc authentication">
          <div className="brand-lockup">
            <div className="brand-mark" aria-hidden="true">
              <span />
              <span />
              <span />
            </div>
            <span>Career Arc</span>
          </div>
          <div className="aside-copy">
            <p className="eyebrow">Career intelligence</p>
            <h1 className="aside-heading">Career intelligence, with direction.</h1>
            <p className="aside-description">
              Understand your strengths, see what comes next, and move your career forward with intention.
            </p>
          </div>
          <div className="trajectory" aria-label="Career trajectory: you, skills, experience, target">
            <div className="trajectory-heading">
              <span>Career trajectory</span>
              <span>01 / 04</span>
            </div>
            <div className="trajectory-track">
              <span className="trajectory-path" aria-hidden="true" />
              {[
                ["YOU", "01"],
                ["SKILLS", "02"],
                ["EXPERIENCE", "03"],
                ["TARGET", "04"],
              ].map(([label, number], index) => (
                <div className={`trajectory-stop trajectory-stop-${index + 1}`} key={label}>
                  <span className="trajectory-node" aria-hidden="true" />
                  <span className="trajectory-label">{label}</span>
                  <span className="trajectory-number">{number}</span>
                </div>
              ))}
            </div>
          </div>
        </aside>
        <section className="auth-panel" aria-labelledby="auth-title">
          <div className="auth-panel-inner">{children}</div>
        </section>
      </div>
    </main>
  );
}