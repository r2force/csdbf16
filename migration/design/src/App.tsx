import { useEffect, useState } from "react";
import { PawTrail } from "./fx";
import Plan from "./Plan";
import { Contacts, Footer, Hours, News, Paths, Services } from "./Sections";
import { Header, Hero } from "./Top";

const isPlan = () => window.location.hash.startsWith("#/plan");

export default function App() {
  const [plan, setPlan] = useState(isPlan);

  useEffect(() => {
    const on = () => {
      const p = isPlan();
      setPlan(p);
      if (p) window.scrollTo({ top: 0 });
    };
    window.addEventListener("hashchange", on);
    return () => window.removeEventListener("hashchange", on);
  }, []);

  if (plan) return <Plan />;

  return (
    <>
      <PawTrail />
      <Header />
      <main>
        <Hero />
        <Paths />
        <News />
        <Services />
        <Hours />
        <Contacts />
      </main>
      <Footer />
    </>
  );
}
