import { useEffect, useState } from "react";
import { ufaNow } from "./hours";

/** Текущее время в Уфе, обновляется раз в 30 секунд */
export function useNow() {
  const [now, setNow] = useState(ufaNow);
  useEffect(() => {
    const id = window.setInterval(() => setNow(ufaNow()), 30000);
    return () => window.clearInterval(id);
  }, []);
  return now;
}
