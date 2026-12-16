import { LogoutButton } from "@/components/auth/LogoutButton";

export default function DashboardPage() {
  return (
    <main className="min-h-screen bg-[#172F50] px-6 py-8 text-[#F5F7FA] sm:px-10">
      <header className="mx-auto flex w-full max-w-5xl items-center justify-between border-b border-[#D8E3EF]/20 pb-6">
        <div>
          <p className="text-sm font-medium uppercase tracking-[0.2em] text-[#E8A58B]">Career Arc</p>
          <h1 className="mt-1 text-xl font-semibold">Your career workspace</h1>
        </div>
        <LogoutButton />
      </header>

      <section className="mx-auto mt-12 w-full max-w-5xl" aria-labelledby="dashboard-title">
        <p className="text-sm font-medium uppercase tracking-[0.18em] text-[#E8A58B]">A clearer direction</p>
        <h2 id="dashboard-title" className="mt-3 text-3xl font-semibold tracking-tight sm:text-4xl">
          Your next chapter starts here.
        </h2>
        <p className="mt-4 max-w-2xl leading-7 text-[#D8E3EF]">
          Career Arc will help you understand your experience, recognize your strengths, and choose a considered next step.
        </p>
      </section>
    </main>
  );
}
