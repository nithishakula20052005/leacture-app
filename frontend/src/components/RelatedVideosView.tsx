import React, { useEffect, useState } from 'react';
import {
  ExternalLink,
  Search,
  Tv,
  Play,
  Globe,
  RefreshCw,
  Clock,
  GraduationCap,
} from 'lucide-react';
import { Lecture, RecommendedVideo } from '../types';
import { api } from '../services/api';

interface RelatedVideosViewProps {
  lecture: Lecture;
}

export const RelatedVideosView: React.FC<RelatedVideosViewProps> = ({ lecture }) => {
  const [videos, setVideos] = useState<RecommendedVideo[]>(lecture.recommendedVideos || []);
  const [filterText, setFilterText] = useState('');
  const [selectedPlatform, setSelectedPlatform] = useState<string>('all');
  const [webSearchQuery, setWebSearchQuery] = useState('');
  const [refreshing, setRefreshing] = useState(false);

  useEffect(() => {
    setVideos(lecture.recommendedVideos || []);
    setSelectedPlatform('all');
    setFilterText('');
    setWebSearchQuery(lecture.title);
  }, [lecture.id, lecture.recommendedVideos, lecture.title]);

  const platforms = Array.from(new Set(videos.map((v) => v.platform)));

  const filteredVideos = videos.filter((v) => {
    const q = filterText.toLowerCase();
    const matchesText =
      !q ||
      v.title.toLowerCase().includes(q) ||
      v.channel.toLowerCase().includes(q) ||
      v.description.toLowerCase().includes(q) ||
      v.topics.some((t) => t.toLowerCase().includes(q));
    const matchesPlatform = selectedPlatform === 'all' || v.platform === selectedPlatform;
    return matchesText && matchesPlatform;
  });

  const handleFindMore = async () => {
    const q = webSearchQuery.trim() || lecture.title;
    setRefreshing(true);
    try {
      const results = await api.getRecommendedVideos(undefined, q);
      setVideos(results);
      setSelectedPlatform('all');
    } catch {
      // Keep existing videos
    } finally {
      setRefreshing(false);
    }
  };

  const openSearch = (base: string) => {
    const q = encodeURIComponent(webSearchQuery.trim() || lecture.title);
    window.open(`${base}${q}`, '_blank', 'noopener,noreferrer');
  };

  return (
    <div className="space-y-6 max-w-6xl mx-auto">
      {/* Header & Search */}
      <div className="bg-slate-900/90 border border-slate-800 rounded-2xl p-6 shadow-xl space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-rose-600 to-amber-500 text-white flex items-center justify-center shadow-md shadow-rose-600/25">
              <Tv className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center gap-2 flex-wrap">
                <h3 className="text-base sm:text-lg font-bold text-white">Similar Videos</h3>
                <span className="px-2 py-0.5 rounded-full text-[10px] font-mono font-bold bg-rose-500/15 text-rose-300 border border-rose-500/30">
                  {videos.length} Links
                </span>
              </div>
              <p className="text-xs text-slate-400 mt-0.5">
                Related video lectures from YouTube, MIT OCW, Stanford &amp; Coursera
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-1.5 bg-slate-950/60 p-1 rounded-xl border border-slate-800 text-xs">
            <button
              onClick={() => setSelectedPlatform('all')}
              className={`px-3 py-1 rounded-lg transition-all ${
                selectedPlatform === 'all'
                  ? 'bg-rose-600 text-white font-semibold'
                  : 'text-slate-400 hover:text-white'
              }`}
            >
              All
            </button>
            {platforms.map((p) => (
              <button
                key={p}
                onClick={() => setSelectedPlatform(p)}
                className={`px-3 py-1 rounded-lg transition-all ${
                  selectedPlatform === p
                    ? 'bg-rose-600 text-white font-semibold'
                    : 'text-slate-400 hover:text-white'
                }`}
              >
                {p}
              </button>
            ))}
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          <div className="relative">
            <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={filterText}
              onChange={(e) => setFilterText(e.target.value)}
              placeholder="Filter curated videos..."
              className="w-full bg-slate-950/60 border border-slate-800 rounded-xl pl-10 pr-4 py-2.5 text-xs sm:text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-rose-500/40"
            />
          </div>

          <div className="flex gap-2">
            <input
              type="text"
              value={webSearchQuery}
              onChange={(e) => setWebSearchQuery(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleFindMore()}
              placeholder="Search topic across the web..."
              className="flex-1 bg-slate-950/60 border border-slate-800 rounded-xl px-3.5 py-2.5 text-xs sm:text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/40"
            />
            <button
              onClick={handleFindMore}
              disabled={refreshing}
              className="inline-flex items-center gap-1.5 px-3.5 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold transition-colors disabled:opacity-50"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${refreshing ? 'animate-spin' : ''}`} />
              Find
            </button>
          </div>
        </div>

        {/* External Quick Search Launchers */}
        <div className="flex flex-wrap items-center gap-2 pt-1 text-xs">
          <span className="text-slate-400 flex items-center gap-1">
            <Globe className="w-3.5 h-3.5" /> Search directly on:
          </span>
          <button
            onClick={() => openSearch('https://www.youtube.com/results?search_query=')}
            className="px-3 py-1 rounded-lg bg-slate-800 hover:bg-rose-600/20 text-slate-200 hover:text-rose-300 border border-slate-700 transition-colors"
          >
            YouTube
          </button>
          <button
            onClick={() => openSearch('https://ocw.mit.edu/search/?q=')}
            className="px-3 py-1 rounded-lg bg-slate-800 hover:bg-indigo-600/20 text-slate-200 hover:text-indigo-300 border border-slate-700 transition-colors"
          >
            MIT OpenCourseWare
          </button>
          <button
            onClick={() => openSearch('https://scholar.google.com/scholar?q=')}
            className="px-3 py-1 rounded-lg bg-slate-800 hover:bg-emerald-600/20 text-slate-200 hover:text-emerald-300 border border-slate-700 transition-colors"
          >
            Google Scholar
          </button>
        </div>
      </div>

      {/* Video Cards Grid */}
      {filteredVideos.length === 0 ? (
        <div className="bg-slate-900/70 border border-slate-800 rounded-2xl p-10 text-center text-slate-400 text-sm">
          No matching videos found. Try another filter or click <strong>Find</strong> above.
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {filteredVideos.map((video) => (
            <a
              key={video.id}
              href={video.url}
              target="_blank"
              rel="noopener noreferrer"
              className="group bg-slate-900/90 border border-slate-800 hover:border-rose-500/40 rounded-2xl overflow-hidden shadow-lg transition-all flex flex-col hover:-translate-y-0.5"
            >
              <div className="relative aspect-video bg-slate-800 overflow-hidden">
                <img
                  src={video.thumbnailUrl}
                  alt={video.title}
                  loading="lazy"
                  className="w-full h-full object-cover opacity-80 group-hover:opacity-100 group-hover:scale-105 transition-all duration-300"
                />
                <div className="absolute inset-0 bg-gradient-to-t from-slate-950/90 via-slate-950/20 to-transparent" />
                <div className="absolute top-3 left-3 px-2 py-0.5 rounded-full bg-slate-950/80 border border-slate-700 text-[10px] font-bold text-slate-200">
                  {video.platform}
                </div>
                <div className="absolute top-3 right-3 px-2 py-0.5 rounded-full bg-emerald-500/20 border border-emerald-500/40 text-[10px] font-mono font-bold text-emerald-300">
                  {video.relevanceScore}% match
                </div>
                <div className="absolute bottom-3 left-3 right-3 flex items-center justify-between">
                  <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-slate-950/80 text-[11px] font-mono text-slate-200">
                    <Clock className="w-3 h-3 text-rose-400" />
                    {video.duration}
                  </span>
                  <div className="w-9 h-9 rounded-full bg-rose-600/90 group-hover:bg-rose-500 flex items-center justify-center shadow-lg transition-colors">
                    <Play className="w-4 h-4 text-white fill-white ml-0.5" />
                  </div>
                </div>
              </div>

              <div className="p-4 flex-1 flex flex-col justify-between space-y-3">
                <div className="space-y-1.5">
                  <h4 className="text-sm font-bold text-white group-hover:text-rose-200 line-clamp-2 transition-colors">
                    {video.title}
                  </h4>
                  <p className="text-[11px] font-medium text-indigo-300 flex items-center gap-1">
                    <GraduationCap className="w-3.5 h-3.5" />
                    {video.channel}
                  </p>
                  <p className="text-xs text-slate-400 line-clamp-2 leading-relaxed">
                    {video.description}
                  </p>
                </div>

                <div className="flex items-center justify-between pt-2 border-t border-slate-800/80">
                  <div className="flex flex-wrap gap-1">
                    {video.topics.slice(0, 2).map((t) => (
                      <span
                        key={t}
                        className="px-2 py-0.5 rounded bg-slate-800 text-[10px] font-medium text-slate-300"
                      >
                        {t}
                      </span>
                    ))}
                  </div>
                  <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-rose-400 group-hover:translate-x-0.5 transition-transform">
                    Watch <ExternalLink className="w-3 h-3" />
                  </span>
                </div>
              </div>
            </a>
          ))}
        </div>
      )}
    </div>
  );
};
