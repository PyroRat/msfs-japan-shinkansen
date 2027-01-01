"""Plan coordinates of a station that is made for its place (shinagawa.py, omiya.py)"""
import numpy as np,shapely
class Plan:
    """plan coordinates of a station: s along a line of points g (longitude, latitude) with the places q, y to the left of it. True metres (x north, y west) start at the point i0"""
    def __init__(o,g,q,i0):
        g=np.asarray(g); o.LO1,o.LA1=g[i0]; e2=.00669438; w=1-e2*np.sin(np.radians(o.LA1))**2; o.MN=np.pi/180*6378137*(1-e2)/w**1.5; o.ME=np.pi/180*6378137/w**.5*np.cos(np.radians(o.LA1))
        o.C=o.G2T(g); o.Q=np.asarray(q); t=np.gradient(o.C,axis=0); t/=np.linalg.norm(t,axis=1)[:,None]; o.L=np.c_[-t[:,1],t[:,0]]; o.line=shapely.LineString(o.C); o.arc=np.r_[0,np.cumsum(np.hypot(*np.diff(o.C,axis=0).T))]
    def G2T(o,g): return np.c_[(np.asarray(g)[:,1]-o.LA1)*o.MN,-(np.asarray(g)[:,0]-o.LO1)*o.ME]
    def T2G(o,t): return np.c_[o.LO1-np.asarray(t)[:,1]/o.ME,o.LA1+np.asarray(t)[:,0]/o.MN]
    def W(o,s,y):
        """plan -> true metres"""
        s,y=np.broadcast_arrays(np.asarray(s,float),np.asarray(y,float)); f=lambda a:np.interp(s,o.Q,a); return np.stack([f(o.C[:,0])+f(o.L[:,0])*y,f(o.C[:,1])+f(o.L[:,1])*y],-1)
    def P(o,t):
        """true metres -> plan"""
        t=np.atleast_2d(t); a=np.array([o.line.project(shapely.Point(x)) for x in t]); s=np.interp(a,o.arc,o.Q); return np.c_[s,((t-o.W(s,0))*np.c_[np.interp(s,o.Q,o.L[:,0]),np.interp(s,o.Q,o.L[:,1])]).sum(1)]
