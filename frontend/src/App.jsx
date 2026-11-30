import React, { useEffect, useMemo, useState } from "react";
import {
  Activity, ArrowRight, Bookmark, Check, ChevronDown, Clapperboard, Compass,
  Film, Heart, Home, LogOut, Menu, Search, Settings, Shield, Sparkles,
  Star, TrendingUp, User, Users, X, BarChart3, Play, SlidersHorizontal
} from "lucide-react";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from "recharts";

const API = import.meta.env.VITE_API_URL || "http://127.0.0.1:5000";
const request = async (path, options = {}, token = "") => {
  const res = await fetch(`${API}${path}`, {
    ...options,
    headers: { "Content-Type": "application/json", ...(token ? { Authorization: `Bearer ${token}` } : {}), ...(options.headers || {}) }
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || "Something went wrong");
  return data;
};

const nav = [
  ["Home", Home], ["Discover", Compass], ["For You", Sparkles],
  ["My List", Bookmark], ["Analytics", BarChart3]
];
const fallbackGradients = ["linear-gradient(145deg,#20314c,#111827 65%,#5b3474)", "linear-gradient(145deg,#4c2434,#101522 70%,#243f5c)", "linear-gradient(145deg,#1f4a50,#111827 70%,#51376d)", "linear-gradient(145deg,#493c27,#111827 70%,#244b68)"];

function Poster({ movie, index = 0, onClick }) {
  return <button className="poster-card" onClick={() => onClick?.(movie)} title={movie.title}>
    <div className="poster-art" style={{ backgroundImage: movie.poster ? `linear-gradient(180deg,transparent 45%,rgba(5,7,13,.95)),url("${movie.poster}")` : fallbackGradients[index % fallbackGradients.length] }}>
      {!movie.poster && <div className="poster-fallback"><Film size={28}/><span>{movie.title}</span><small>{movie.year}</small></div>}
      <div className="poster-overlay"><span className="poster-genre">{movie.genres?.slice(0,2).join(" · ") || "Featured"}</span><strong>{movie.title}</strong><span className="poster-cta"><Play size={13} fill="currentColor"/> View details</span></div>
      {movie.score != null && <span className="match-pill">{Math.round(movie.score * 100)}% match</span>}
    </div>
  </button>;
}

function Auth({ onAuth }) {
  const [mode, setMode] = useState("login");
  const [form, setForm] = useState({ name: "", email: "", password: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const submit = async e => {
    e.preventDefault(); setError(""); setBusy(true);
    try {
      const data = await request(`/api/auth/${mode}`, { method: "POST", body: JSON.stringify(form) });
      onAuth(data);
    } catch (err) { setError(err.message); } finally { setBusy(false); }
  };
  return <div className="auth-screen">
    <div className="auth-backdrop"></div>
    <div className="auth-brand"><div className="brand-mark"><Clapperboard size={21}/></div><span>RECOMMENDIFY<span className="brand-ai"> AI</span></span></div>
    <form className="auth-card" onSubmit={submit}>
      <span className="eyebrow"><Sparkles size={14}/> YOUR NEXT FAVORITE STARTS HERE</span>
      <h1>{mode === "login" ? "Welcome back." : "Create your account."}</h1>
      <p className="muted">{mode === "login" ? "Sign in to discover films picked around your taste." : "Build your taste profile and unlock smarter movie picks."}</p>
      {mode === "register" && <label>Your name<input required value={form.name} onChange={e=>setForm({...form,name:e.target.value})} placeholder="Alex Morgan"/></label>}
      <label>Email address<input type="email" required value={form.email} onChange={e=>setForm({...form,email:e.target.value})} placeholder="you@example.com"/></label>
      <label>Password<input type="password" minLength="8" required value={form.password} onChange={e=>setForm({...form,password:e.target.value})} placeholder="At least 8 characters"/></label>
      {error && <div className="error-box">{error}</div>}
      <button className="btn btn-primary full" disabled={busy}>{busy ? "Please wait..." : mode === "login" ? "Sign in" : "Create account"} <ArrowRight size={16}/></button>
      <p className="auth-switch">{mode === "login" ? "New to Recommendify?" : "Already have an account?"} <button type="button" onClick={()=>{setMode(mode==="login"?"register":"login");setError("");}}>{mode==="login"?"Create account":"Sign in"}</button></p>
    </form>
    <div className="auth-foot">PERSONALIZED DISCOVERY · POWERED BY MACHINE LEARNING</div>
  </div>;
}

function MovieModal({ movie, token, onClose, onUpdated }) {
  const [rating, setRating] = useState(0);
  const [saved, setSaved] = useState(false);
  const [message, setMessage] = useState("");
  const [details, setDetails] = useState(movie);
  useEffect(() => {
    setDetails(movie);
    request(`/api/movies/${movie.id}`).then(d=>setDetails(d.movie)).catch(()=>{});
    request("/api/favorites", {}, token).then(d=>setSaved(d.items.some(x=>x.id===movie.id))).catch(()=>{});
  }, [movie.id, token]);
  const rate = async value => {
    try { await request("/api/ratings", {method:"POST",body:JSON.stringify({movie_id:movie.id,rating:value})}, token); setRating(value); setMessage("Your rating has been saved."); onUpdated(); }
    catch(e) { setMessage(e.message); }
  };
  const favorite = async () => {
    try { const d=await request(`/api/favorites/${movie.id}`,{method:"POST"},token); setSaved(d.saved); setMessage(d.saved?"Added to your list.":"Removed from your list."); onUpdated(); }
    catch(e) { setMessage(e.message); }
  };
  return <div className="modal-backdrop" onClick={onClose}><div className="movie-modal" onClick={e=>e.stopPropagation()}>
    <button className="icon-btn modal-close" onClick={onClose}><X/></button>
    <div className="modal-hero" style={{backgroundImage: details.poster ? `linear-gradient(90deg,#0b0e17 4%,rgba(11,14,23,.62) 60%,rgba(11,14,23,.2)),url("${details.poster}")` : fallbackGradients[0]}}>
      <div><span className="eyebrow">MOVIE PROFILE</span><h2>{details.title}</h2><p>{details.year} {details.genres?.length ? `· ${details.genres.join(" / ")}` : ""}</p></div>
    </div>
    <div className="modal-body"><p>{details.overview || "Explore this title and rate it to improve your recommendations."}</p>
      <div className="modal-actions"><button className={`btn ${saved?"btn-secondary":"btn-outline"}`} onClick={favorite}><Heart size={16} fill={saved?"currentColor":"none"}/>{saved?"Saved to My List":"Add to My List"}</button></div>
      <div className="rating-panel"><div><strong>Rate this movie</strong><small>Your ratings personalize the hybrid model.</small></div><div className="stars">{[1,2,3,4,5].map(n=><button key={n} onClick={()=>rate(n)} aria-label={`Rate ${n} stars`}><Star fill={n<=rating?"#f5bd58":"none"} color={n<=rating?"#f5bd58":"#6f7483"}/></button>)}</div></div>
      {message && <div className="success-note">{message}</div>}
    </div>
  </div></div>;
}

export default function App() {
  const [token,setToken] = useState(localStorage.getItem("rec_token") || "");
  const [user,setUser] = useState(null);
  const [page,setPage] = useState("Home");
  const [movies,setMovies] = useState([]);
  const [recommendations,setRecommendations] = useState([]);
  const [recMode,setRecMode] = useState("");
  const [analytics,setAnalytics] = useState(null);
  const [favorites,setFavorites] = useState([]);
  const [ratings,setRatings] = useState([]);
  const [selected,setSelected] = useState(null);
  const [query,setQuery] = useState("");
  const [genre,setGenre] = useState("");
  const [genres,setGenres] = useState([]);
  const [busy,setBusy] = useState(false);
  const [error,setError] = useState("");
  const [health,setHealth] = useState(null);
  const [admin,setAdmin] = useState(null);
  const [mobileNav,setMobileNav] = useState(false);

  const loadAll = async (t=token) => {
    if (!t) return;
    setBusy(true); setError("");
    try {
      const [m,r,a,f,rr,h] = await Promise.all([
        request("/api/movies?limit=200"), request("/api/recommendations",{},t),
        request("/api/analytics",{},t), request("/api/favorites",{},t),
        request("/api/ratings",{},t), request("/api/health")
      ]);
      setMovies(m.items); setGenres(m.genres); setRecommendations(r.items); setRecMode(r.mode);
      setAnalytics(a); setFavorites(f.items); setRatings(rr.items); setHealth(h);
    } catch(e) { setError(e.message); if(e.message.includes("log in")) logout(); }
    finally { setBusy(false); }
  };
  useEffect(() => {
    if (token) request("/api/auth/me",{},token).then(d=>setUser(d.user)).catch(()=>logout());
    request("/api/health").then(setHealth).catch(()=>{});
  }, []);
  useEffect(() => { if(token && user) loadAll(token); }, [token,user?.id]);
  const logout = () => { localStorage.removeItem("rec_token"); setToken(""); setUser(null); setAdmin(null); };
  const onAuth = data => { localStorage.setItem("rec_token",data.token); setToken(data.token); setUser(data.user); };
  const refresh = () => loadAll(token);
  const filteredMovies = useMemo(()=>movies.filter(m=>(!query || m.title.toLowerCase().includes(query.toLowerCase())) && (!genre || m.genres.some(g=>g.toLowerCase()===genre.toLowerCase()))),[movies,query,genre]);
  const openAdmin = async () => { try { setAdmin(await request("/api/admin/overview",{},token)); setPage("Admin"); } catch(e) { setError(e.message); } };
  if (!token || !user) return <Auth onAuth={onAuth}/>;

  const hero = recommendations[0] || movies[2];
  const genreData = analytics?.genre_distribution || [];
  const pageTitle = page === "For You" ? "Made for your taste" : page === "My List" ? "Your saved collection" : page;

  return <div className="app-shell">
    <aside className={`sidebar ${mobileNav?"show":""}`}>
      <div className="brand"><div className="brand-mark"><Clapperboard size={20}/></div><div>RECOMMENDIFY<span>AI</span></div><button className="mobile-close icon-btn" onClick={()=>setMobileNav(false)}><X/></button></div>
      <div className="side-label">DISCOVER</div>
      <nav>{nav.map(([label,Icon])=><button key={label} className={`nav-item ${page===label?"active":""}`} onClick={()=>{setPage(label);setMobileNav(false);}}><Icon size={18}/>{label}{label==="For You"&&<span className="nav-dot"/>}</button>)}</nav>
      <div className="side-divider"/>
      <div className="side-label">YOUR SPACE</div>
      <button className={`nav-item ${page==="Profile"?"active":""}`} onClick={()=>setPage("Profile")}><User size={18}/>My Profile</button>
      <button className="nav-item" onClick={openAdmin}><Shield size={18}/>Admin Console</button>
      <div className="sidebar-bottom"><div className="mini-profile"><div className="avatar">{user.name?.[0]?.toUpperCase()}</div><div><strong>{user.name}</strong><small>{user.is_admin?"Administrator":"Member"}</small></div><button className="icon-btn" onClick={logout} title="Sign out"><LogOut size={16}/></button></div><div className="model-status"><span className="status-led"/><span>AI ENGINE {health?.collaborative_available?"ONLINE":"READY"}</span></div></div>
    </aside>

    <main className="main-area">
      <header className="topbar">
        <button className="icon-btn menu-toggle" onClick={()=>setMobileNav(true)}><Menu/></button>
        <div className="breadcrumb">RECOMMENDIFY <span>/</span> <b>{page.toUpperCase()}</b></div>
        <div className="top-actions"><div className="search-box"><Search size={16}/><input placeholder="Find a movie..." value={query} onChange={e=>{setQuery(e.target.value);setPage("Discover");}}/><kbd>⌘ K</kbd></div><button className="icon-btn" onClick={()=>setPage("Profile")}><User size={18}/></button><div className="avatar small">{user.name?.[0]?.toUpperCase()}</div></div>
      </header>

      <div className="content">
        {error && <div className="error-box page-error">{error}<button onClick={()=>setError("")}><X size={14}/></button></div>}
        {page==="Home" && <>
          <section className="hero-banner" style={{backgroundImage:hero?.poster?`linear-gradient(90deg,#0a0d16 0%,rgba(10,13,22,.88) 43%,rgba(10,13,22,.1) 100%),url("${hero.poster}")`:undefined}}>
            <div className="hero-content"><span className="eyebrow"><Sparkles size={14}/> YOUR PERSONAL CINEMA</span><h1>Stories worth<br/><em>staying in for.</em></h1><p>Discover your next obsession with recommendations shaped by your taste, not just what's trending.</p><div className="hero-buttons"><button className="btn btn-primary" onClick={()=>setPage("For You")}><Play size={16} fill="currentColor"/> Explore For You</button><button className="btn btn-outline" onClick={()=>setPage("Discover")}><Compass size={16}/> Browse library</button></div></div>
            <div className="hero-bottom"><span><span className="status-led"/> PERSONALIZED DISCOVERY</span><span>{movies.length.toLocaleString()} TITLES IN CATALOG</span></div>
          </section>
          <section className="stat-grid">
            <Stat icon={Film} label="MOVIES EXPLORED" value={analytics?.catalog_size??"—"} detail="Available in catalog"/>
            <Stat icon={Star} label="YOUR RATINGS" value={analytics?.my_ratings??0} detail="Help tune your taste profile"/>
            <Stat icon={Heart} label="SAVED TITLES" value={analytics?.my_favorites??0} detail="Your personal collection"/>
            <Stat icon={Activity} label="AVG. YOUR RATING" value={analytics?.my_average_rating?`${analytics.my_average_rating}/5`:"—"} detail="Across your rated movies"/>
          </section>
          <MovieRow title="Picked for your next movie night" subtitle={recMode} items={recommendations.slice(0,6)} onSelect={setSelected}/>
          <MovieRow title="Explore the collection" subtitle="A few places to start" items={movies.slice(0,8)} onSelect={setSelected}/>
          <section className="insight-strip"><div className="insight-icon"><Sparkles/></div><div><strong>Make your recommendations smarter</strong><p>Rate at least 3–5 movies you know well. Your feedback helps the engine understand your preferences.</p></div><button className="text-btn" onClick={()=>setPage("Discover")}>Rate movies <ArrowRight size={15}/></button></section>
        </>}

        {page==="Discover" && <><PageHeading eyebrow="THE LIBRARY" title="Find your next favorite." subtitle="Search the catalog, explore genres and rate movies to teach your recommendation engine."/><div className="filter-bar"><div className="search-box wide"><Search size={17}/><input placeholder="Search titles..." value={query} onChange={e=>setQuery(e.target.value)}/></div><div className="select-wrap"><SlidersHorizontal size={16}/><select value={genre} onChange={e=>setGenre(e.target.value)}><option value="">All genres</option>{genres.map(g=><option key={g}>{g}</option>)}</select><ChevronDown size={14}/></div><span className="result-count">{filteredMovies.length} TITLES</span></div><div className="movie-grid">{filteredMovies.map((m,i)=><Poster key={m.id} movie={m} index={i} onClick={setSelected}/>)}</div></>}

        {page==="For You" && <><PageHeading eyebrow="THE HYBRID ENGINE" title="Made for your taste." subtitle="A blend of movie similarity and community rating patterns, personalized from your feedback."/><div className="model-banner"><div className="model-symbol"><Sparkles/></div><div><strong>{recMode || "Recommendation engine"}</strong><p>{ratings.length<3?"Rate a few movies to build a stronger personal profile.":`Your profile currently contains ${ratings.length} rated movies.`}</p></div><span className="model-chip">α CONTENT / β COLLAB</span></div>{recommendations.length?<div className="movie-grid">{recommendations.map((m,i)=><Poster key={m.id} movie={m} index={i} onClick={setSelected}/>)}</div>:<Empty title="Your recommendations are warming up" text="Explore the library and rate a few movies. Your personalized list will appear here." action={()=>setPage("Discover")}/>}</>}

        {page==="My List" && <><PageHeading eyebrow="YOUR COLLECTION" title="Saved for later." subtitle="All the stories you want to come back to."/><div className="movie-grid">{favorites.map((m,i)=><Poster key={m.id} movie={m} index={i} onClick={setSelected}/>)}</div>{!favorites.length&&<Empty title="Your list is waiting" text="Save movies you want to watch later." action={()=>setPage("Discover")}/>}</>}

        {page==="Analytics" && <><PageHeading eyebrow="YOUR DATA, YOUR TASTE" title="Taste intelligence." subtitle="A snapshot of your activity and the movie catalog powering your recommendations."/><section className="stat-grid"><Stat icon={Star} label="RATINGS GIVEN" value={analytics?.my_ratings??0} detail="Your feedback signals"/><Stat icon={Heart} label="FAVORITES" value={analytics?.my_favorites??0} detail="Saved movies"/><Stat icon={Users} label="DATASET RATINGS" value={(analytics?.dataset_ratings??0).toLocaleString()} detail="MovieLens research ratings"/><Stat icon={Film} label="MOVIE CATALOG" value={(analytics?.catalog_size??0).toLocaleString()} detail="Loaded titles"/></section><div className="panel chart-panel"><div className="panel-heading"><div><span className="eyebrow">CATALOG OVERVIEW</span><h3>Genre distribution</h3></div><span className="panel-tag">TOP GENRES</span></div><div className="chart-wrap"><ResponsiveContainer width="100%" height="100%"><BarChart data={genreData} layout="vertical" margin={{left:18,right:20}}><CartesianGrid stroke="#252a38" horizontal={false}/><XAxis type="number" stroke="#777f91" tickLine={false} axisLine={false}/><YAxis type="category" dataKey="genre" stroke="#a5aaba" tickLine={false} axisLine={false} width={95}/><Tooltip contentStyle={{background:"#151a27",border:"1px solid #30384b",borderRadius:10,color:"#fff"}}/><Bar dataKey="count" fill="#8d6bff" radius={[0,6,6,0]}/></BarChart></ResponsiveContainer></div></div><div className="panel model-explain"><span className="eyebrow">HOW YOUR FEED IS BUILT</span><h3>Two signals. One smarter shortlist.</h3><div className="explain-columns"><div><b>01 / Content similarity</b><p>TF-IDF converts genres and movie text into vectors. Cosine similarity finds titles close to movies you rated highly.</p></div><div><b>02 / Collaborative signal</b><p>Item-item similarity is learned from MovieLens user-rating patterns. Your ratings help surface movies liked by similar audiences.</p></div></div></div></>}

        {page==="Profile" && <><PageHeading eyebrow="ACCOUNT" title="Your movie identity." subtitle="Your activity helps shape a more personal recommendation experience."/><div className="profile-card"><div className="profile-avatar">{user.name?.[0]?.toUpperCase()}</div><div><h2>{user.name}</h2><p>{user.email}</p><span className="panel-tag">{user.is_admin?"ADMINISTRATOR":"MEMBER"}</span></div></div><div className="panel"><div className="panel-heading"><div><span className="eyebrow">YOUR RATINGS</span><h3>Recently rated</h3></div><span className="panel-tag">{ratings.length} TOTAL</span></div>{ratings.slice(0,8).map(r=><div className="rating-row" key={r.movie.id}><span>{r.movie.title}</span><span className="gold-stars">{"★".repeat(Math.round(r.rating))} <small>{r.rating}/5</small></span></div>)}{!ratings.length&&<p className="muted">You have not rated any movies yet.</p>}</div><button className="btn btn-outline logout-btn" onClick={logout}><LogOut size={16}/> Sign out</button></>}

        {page==="Admin" && <><PageHeading eyebrow="CONTROL ROOM" title="Platform overview." subtitle="Administrative snapshot of users, feedback and catalog activity."/><section className="stat-grid"><Stat icon={Users} label="REGISTERED USERS" value={admin?.users??"—"} detail="Website accounts"/><Stat icon={Star} label="USER RATINGS" value={admin?.ratings??"—"} detail="Saved feedback"/><Stat icon={Heart} label="FAVORITES" value={admin?.favorites??"—"} detail="Saved titles"/><Stat icon={Film} label="MOVIES" value={admin?.movies??"—"} detail="Catalog size"/></section><div className="panel"><div className="panel-heading"><div><span className="eyebrow">COMMUNITY</span><h3>Most-rated titles</h3></div></div>{admin?.top_rated?.map(x=><div className="rating-row" key={x.movie.id}><span>{x.movie.title}</span><span className="muted">{x.count} ratings · ★ {x.average}</span></div>)}</div><div className="panel"><div className="panel-heading"><div><span className="eyebrow">ACCOUNTS</span><h3>Recently registered</h3></div></div>{admin?.recent_users?.map(x=><div className="rating-row" key={x.email}><span>{x.name}</span><span className="muted">{x.email}</span></div>)}</div></>}
      </div>
      <footer className="footer"><span>© 2026 RECOMMENDIFY AI</span><span>PERSONALIZED DISCOVERY, POWERED BY MACHINE LEARNING</span><span>BUILT FOR THE LOVE OF FILM</span></footer>
    </main>
    {selected && <MovieModal movie={selected} token={token} onClose={()=>setSelected(null)} onUpdated={refresh}/>}
  </div>;
}

function Stat({icon:Icon,label,value,detail}) { return <div className="stat-card"><div className="stat-top"><span>{label}</span><Icon size={17}/></div><strong>{value}</strong><small>{detail}</small></div>; }
function PageHeading({eyebrow,title,subtitle}) { return <div className="page-heading"><span className="eyebrow">{eyebrow}</span><h1>{title}</h1><p>{subtitle}</p></div>; }
function MovieRow({title,subtitle,items,onSelect}) { return <section className="movie-row"><div className="section-heading"><div><h2>{title}</h2><p>{subtitle}</p></div><span className="row-count">{items.length} TITLES</span></div><div className="row-posters">{items.map((m,i)=><Poster key={m.id} movie={m} index={i} onClick={onSelect}/>)}</div></section>; }
function Empty({title,text,action}) { return <div className="empty-state"><div className="empty-icon"><Clapperboard/></div><h3>{title}</h3><p>{text}</p><button className="btn btn-primary" onClick={action}>Explore movies <ArrowRight size={15}/></button></div>; }
