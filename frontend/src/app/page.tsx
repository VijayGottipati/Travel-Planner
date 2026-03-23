"use client";

import { useState, useRef, useEffect } from "react";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

interface Message {
  role: "user" | "assistant";
  content: string;
}

interface DayData {
  dayNumber: number;
  city: string;
  weather?: { temp?: string; description?: string };
  hotel?: { name: string; rate: number; stars: number; roomType: string; mapLink?: string };
  activities?: { name: string; price: number; visitDuration?: string; mapLink?: string }[];
  meals?: { meal: string; name: string; specialty: string; price: number; mapLink?: string }[];
  dailyCost?: number;
  bookingConfirmations?: Record<string, string>;
}

interface Itinerary {
  summary: { total_cost: number; symbol: string; tier: string; budget_limit?: number };
  days: DayData[];
}

export default function Home() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [budget, setBudget] = useState(2000);
  const [loading, setLoading] = useState(false);
  const [itinerary, setItinerary] = useState<Itinerary | null>(null);
  const [threadId] = useState(`nx_${Date.now()}`);
  const [bookingJson, setBookingJson] = useState<object | null>(null);
  const chatEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  async function sendMessage() {
    if (!input.trim() || loading) return;
    const userMsg = input.trim();
    setInput("");
    setMessages((prev) => [...prev, { role: "user", content: userMsg }]);
    setLoading(true);

    try {
      const res = await fetch(`${API_URL}/graph/invoke`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          thread_id: threadId,
          message: userMsg,
          budget: budget,
          profile_id: "nextjs_user",
        }),
      });
      const data = await res.json();
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: data.reply || "Something went wrong." },
      ]);
      if (data.itinerary) setItinerary(data.itinerary);
    } catch (e) {
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: "Connection error. Is the backend running?" },
      ]);
    }
    setLoading(false);
  }

  const tierColors: Record<string, string> = {
    budget: "from-emerald-500 to-green-400",
    mid: "from-indigo-500 to-purple-500",
    luxury: "from-amber-500 to-red-500",
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-[#0f0c29] via-[#302b63] to-[#24243e] text-white">
      {/* Header */}
      <header className="border-b border-white/10 backdrop-blur-xl bg-white/5 sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 py-4 flex justify-between items-center">
          <div>
            <h1 className="text-2xl font-bold bg-gradient-to-r from-indigo-400 to-purple-400 bg-clip-text text-transparent">
              AI Travel Planner
            </h1>
            <p className="text-xs text-gray-400">Powered by LangGraph + Ollama</p>
          </div>
          <div className="flex items-center gap-4">
            <div className="text-right">
              <label className="text-xs text-gray-400 block">Budget</label>
              <input
                type="range"
                min={200}
                max={10000}
                step={100}
                value={budget}
                onChange={(e) => setBudget(Number(e.target.value))}
                className="w-32 accent-indigo-500"
              />
              <span className="text-sm font-semibold text-indigo-400 ml-2">${budget}</span>
            </div>
          </div>
        </div>
      </header>

      <div className="max-w-7xl mx-auto grid grid-cols-1 lg:grid-cols-2 gap-6 p-4">
        {/* Chat */}
        <div className="flex flex-col">
          <div className="text-lg font-semibold mb-3 text-gray-300">Chat</div>
          <div className="flex-1 overflow-y-auto max-h-[60vh] space-y-3 mb-4 pr-2">
            {messages.map((m, i) => (
              <div key={i} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
                <div
                  className={`max-w-[85%] px-4 py-3 rounded-2xl text-sm ${
                    m.role === "user"
                      ? "bg-gradient-to-r from-indigo-500 to-purple-500 rounded-br-sm"
                      : "bg-white/8 backdrop-blur-lg border border-white/10 rounded-bl-sm text-gray-200"
                  }`}
                >
                  {m.content}
                </div>
              </div>
            ))}
            {loading && (
              <div className="flex justify-start">
                <div className="bg-white/8 backdrop-blur-lg border border-white/10 rounded-2xl rounded-bl-sm px-4 py-3">
                  <div className="flex gap-1">
                    <div className="w-2 h-2 bg-indigo-400 rounded-full animate-bounce" />
                    <div className="w-2 h-2 bg-indigo-400 rounded-full animate-bounce [animation-delay:0.1s]" />
                    <div className="w-2 h-2 bg-indigo-400 rounded-full animate-bounce [animation-delay:0.2s]" />
                  </div>
                </div>
              </div>
            )}
            <div ref={chatEndRef} />
          </div>
          <div className="flex gap-2">
            <input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && sendMessage()}
              placeholder="Where do you want to go?"
              className="flex-1 bg-white/8 border border-white/15 rounded-xl px-4 py-3 text-sm text-white placeholder-gray-500 focus:outline-none focus:border-indigo-500 backdrop-blur-lg"
            />
            <button
              onClick={sendMessage}
              disabled={loading}
              className="bg-gradient-to-r from-indigo-500 to-purple-500 px-6 py-3 rounded-xl text-sm font-semibold hover:opacity-90 transition disabled:opacity-50"
            >
              Send
            </button>
          </div>
        </div>

        {/* Itinerary */}
        <div className="flex flex-col">
          <div className="text-lg font-semibold mb-3 text-gray-300">Your Journey</div>
          {itinerary ? (
            <div className="space-y-4 overflow-y-auto max-h-[70vh] pr-2">
              {/* Budget bar */}
              {itinerary.summary.budget_limit && (
                <div className="bg-white/5 backdrop-blur-lg border border-white/10 rounded-xl p-4">
                  <div className="flex justify-between text-xs text-gray-400 mb-2">
                    <span>Spent: ${itinerary.summary.total_cost}</span>
                    <span>Budget: ${itinerary.summary.budget_limit}</span>
                  </div>
                  <div className="bg-white/10 rounded-full h-2 overflow-hidden">
                    <div
                      className={`h-full rounded-full bg-gradient-to-r ${
                        (itinerary.summary.total_cost / itinerary.summary.budget_limit) < 0.7
                          ? "from-emerald-400 to-green-400"
                          : "from-amber-400 to-red-400"
                      }`}
                      style={{
                        width: `${Math.min((itinerary.summary.total_cost / itinerary.summary.budget_limit) * 100, 100)}%`,
                      }}
                    />
                  </div>
                </div>
              )}

              {/* Day cards */}
              {itinerary.days.map((day) => (
                <div
                  key={day.dayNumber}
                  className="bg-white/5 backdrop-blur-lg border border-white/10 rounded-xl p-5 hover:border-indigo-500/30 transition"
                >
                  <div className="flex items-center gap-3 mb-4">
                    <span className="text-lg font-bold text-indigo-400">
                      Day {day.dayNumber}
                    </span>
                    <span className="text-gray-300">{day.city}</span>
                    <span
                      className={`px-2 py-0.5 rounded-full text-[10px] font-bold uppercase bg-gradient-to-r ${
                        tierColors[itinerary.summary.tier] || tierColors.mid
                      }`}
                    >
                      {itinerary.summary.tier}
                    </span>
                  </div>

                  {day.weather && (
                    <p className="text-xs text-gray-400 mb-3">
                      Weather: {day.weather.temp} | {day.weather.description}
                    </p>
                  )}

                  {day.hotel && (
                    <div className="flex justify-between items-center py-2 border-b border-white/5">
                      <div>
                        <span className="font-medium">{day.hotel.name}</span>
                        <span className="text-yellow-400 text-xs ml-2">
                          {"★".repeat(day.hotel.stars)}
                        </span>
                        <p className="text-xs text-gray-500">{day.hotel.roomType}</p>
                      </div>
                      <span className="text-indigo-400 font-semibold">${day.hotel.rate}/nt</span>
                    </div>
                  )}

                  {day.activities?.map((act, j) => (
                    <div key={j} className="flex justify-between py-2 border-b border-white/5">
                      <span>{act.name}</span>
                      <span className="text-indigo-400 font-semibold">${act.price}</span>
                    </div>
                  ))}

                  {day.meals?.map((meal, j) => (
                    <div key={j} className="flex justify-between py-2 border-b border-white/5">
                      <div>
                        <span>{meal.name}</span>
                        <p className="text-xs text-gray-500">Famous for: {meal.specialty}</p>
                      </div>
                      <span className="text-indigo-400 font-semibold">${meal.price}</span>
                    </div>
                  ))}

                  {day.bookingConfirmations && (
                    <div className="flex gap-2 mt-3 flex-wrap">
                      {Object.entries(day.bookingConfirmations).map(([k, v]) => (
                        <span
                          key={k}
                          className="px-2 py-1 rounded-lg bg-emerald-500/15 text-emerald-400 text-[10px] font-semibold"
                        >
                          CONFIRMED: {k.toUpperCase()} {v}
                        </span>
                      ))}
                    </div>
                  )}

                  <div className="text-right mt-3 text-indigo-400 font-bold">
                    Daily: ${day.dailyCost}
                  </div>
                </div>
              ))}

              {/* Book button */}
              <button
                onClick={() => {
                  setBookingJson({
                    status: "CONFIRMED",
                    booking_id: `BK-${Date.now()}`,
                    total_cost: itinerary.summary.total_cost,
                    tier: itinerary.summary.tier,
                    destination: itinerary.days[0]?.city || "Unknown",
                    confirmation_time: new Date().toISOString(),
                  });
                }}
                className="w-full bg-gradient-to-r from-indigo-500 to-purple-500 py-4 rounded-xl font-bold text-lg hover:opacity-90 transition"
              >
                Book Entire Trip
              </button>

              {bookingJson && (
                <div className="bg-emerald-500/10 border border-emerald-500/30 rounded-xl p-4">
                  <p className="text-emerald-400 font-semibold mb-2">Trip Booked Successfully!</p>
                  <pre className="text-xs text-gray-300 overflow-x-auto">
                    {JSON.stringify(bookingJson, null, 2)}
                  </pre>
                </div>
              )}
            </div>
          ) : (
            <div className="flex flex-col items-center justify-center h-64 text-gray-500">
              <span className="text-5xl mb-4">✈️</span>
              <p>Your itinerary will appear here</p>
              <p className="text-sm">Start chatting to plan your dream trip</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
