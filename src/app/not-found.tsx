import { ImperialButton } from "@/components/ui/ImperialButton";

export default function NotFoundPage() {
  return (
    <main className="neural-grid-bg flex min-h-screen flex-col items-center justify-center px-5 text-center">
      <p className="font-[family-name:var(--font-mono)] text-xs uppercase tracking-[0.28em] text-[#D4AF37]">
        Signal Lost // 404
      </p>
      <h1 className="mt-3 font-[family-name:var(--font-cinzel)] text-4xl font-semibold text-[#FFF5ED] sm:text-5xl">
        Node Not Found
      </h1>
      <p className="mt-3 max-w-md text-sm text-[#FFF5ED]/70">
        The requested route does not exist in the DATRONIX &apos;27 architecture.
      </p>
      <div className="mt-7">
        <ImperialButton href="/" variant="primary" size="md">
          Return to The Core
        </ImperialButton>
      </div>
    </main>
  );
}
