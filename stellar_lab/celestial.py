"""Orthographic projection of a unit celestial sphere (angles in degrees)."""
import math


def project(ra, dec, azimuth=35., elevation=20.):
    a, d, e = map(math.radians, (ra-azimuth, dec, elevation))
    x = math.cos(d)*math.sin(a)
    y = math.sin(d)*math.cos(e)-math.cos(d)*math.cos(a)*math.sin(e)
    depth = math.sin(d)*math.sin(e)+math.cos(d)*math.cos(a)*math.cos(e)
    return x, y, depth


# Conventional fixed Greenwich sidereal angle at J2000.0 (UT1 approximation).
GREENWICH_RA = 280.46061837


def earth_disk(texture, azimuth, elevation, size=256):
    """Inverse orthographic sampling of a north-up equirectangular Earth map."""
    import numpy as np
    q = np.linspace(-1, 1, size)
    x, y = np.meshgrid(q, q[::-1])
    r2 = x*x+y*y
    z = np.sqrt(np.maximum(0, 1-r2))
    e = np.deg2rad(elevation)
    lat = np.arcsin(np.clip(y*np.cos(e)+z*np.sin(e), -1, 1))
    ra = azimuth+np.rad2deg(np.arctan2(x,z*np.cos(e)-y*np.sin(e)))
    lon = (ra-GREENWICH_RA+180)%360
    h,w = texture.shape[:2]
    col = np.minimum(w-1,(lon/360*w).astype(int))
    row = np.clip(((90-np.rad2deg(lat))/180*h).astype(int),0,h-1)
    rgb = texture[row,col,:3].astype(float)
    if texture.dtype.kind in 'ui':
        rgb /= 255
    rgb *= (.72+.28*z)[...,None]
    return np.dstack((rgb,(r2<=1).astype(float)))


def split_depth(points):
    """Split projected polyline at the limb, interpolating depth-zero crossings.

    Return front and rear (x, y) sequences with NaN breaks between runs.
    """
    front, rear = [], []
    previous = None
    for x, y, z in points:
        target = front if z >= 0 else rear
        if previous is not None:
            px, py, pz = previous
            if (pz >= 0) != (z >= 0):
                t = pz / (pz-z)
                edge = (px+t*(x-px), py+t*(y-py))
                old = front if pz >= 0 else rear
                old.extend((edge, (math.nan, math.nan)))
                target.append(edge)
        target.append((x,y))
        previous = (x,y,z)
    return front, rear


def earth_cardinal_points(azimuth, elevation):
    """Geographic reference points in the fixed J2000 Earth orientation."""
    return [(label, project(GREENWICH_RA + lon, lat, azimuth, elevation))
            for label, lon, lat in (("N", 0, 90), ("S", 0, -90),
                                    ("E", 90, 0), ("W", -90, 0))]


def loop_disk(azimuth, elevation, start, end, size=384):
    """Project the RA interval on both hemispheres; front takes precedence."""
    import numpy as np
    q = np.linspace(-1, 1, size)
    x, y = np.meshgrid(q, q[::-1])
    r2 = x*x+y*y
    z = np.sqrt(np.maximum(0, 1-r2))
    e = np.deg2rad(elevation)
    def mask(depth):
        ra = (azimuth + np.rad2deg(np.arctan2(x, depth*np.cos(e)-y*np.sin(e)))) % 360
        return (ra >= 360*start) & (ra <= 360*end) & (r2 <= 1)
    front, rear = mask(z), mask(-z)
    rgba = np.zeros((size,size,4))
    rgba[:,:,:3] = (.396,.729,.941)
    rgba[:,:,3] = np.where(front,.20,np.where(rear,.09,0.))
    return rgba
