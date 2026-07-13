// Leaflet Map Integration Module for Nearhood

// Abuja center default coordinates
const DEFAULT_LAT = 9.05785;
const DEFAULT_LNG = 7.49508;

let currentMarkers = [];

/**
 * Initialize the Leaflet map
 * @returns {L.Map}
 */
export function addMap() {
    // Check if the body contains default home coords (set via profile/auth)
    const body = document.body;
    const homeLatStr = body.getAttribute('data-home-lat');
    const homeLngStr = body.getAttribute('data-home-lng');
    
    let centerLat = DEFAULT_LAT;
    let centerLng = DEFAULT_LNG;
    
    if (homeLatStr && homeLngStr) {
        centerLat = parseFloat(homeLatStr);
        centerLng = parseFloat(homeLngStr);
    }
    
    const map = L.map('map').setView([centerLat, centerLng], 14);
    
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        maxZoom: 19,
        attribution: '© OpenStreetMap contributors'
    }).addTo(map);
    
    return map;
}

/**
 * Clear existing markers from the map
 */
export function clearMapMarkers() {
    currentMarkers.forEach(marker => marker.remove());
    currentMarkers = [];
}

/**
 * Plot places on the Leaflet map
 * @param {L.Map} map 
 * @param {Array} places 
 */
export function plotPlacesOnMap(map, places) {
    clearMapMarkers();
    
    // Group overlapping markers to spread them slightly
    const coordinatesCount = {};
    
    places.forEach(place => {
        if (!place.latitude || !place.longitude) return;
        
        let lat = parseFloat(place.latitude);
        let lng = parseFloat(place.longitude);
        
        // Key based on coordinate rounded to 5 decimals (approx 1 meter)
        const key = `${lat.toFixed(5)},${lng.toFixed(5)}`;
        if (coordinatesCount[key] !== undefined) {
            // Spiral out slightly
            const count = coordinatesCount[key];
            const angle = count * (2 * Math.PI / 8); // Spread up to 8 positions
            const radius = 0.00012; // approx 12 meters offset
            lat += radius * Math.sin(angle);
            lng += radius * Math.cos(angle);
            coordinatesCount[key] = count + 1;
        } else {
            coordinatesCount[key] = 1;
        }
        
        // Custom emoji icons based on category
        let markerEmoji = '📍';
        const type = place.store_type;
        
        if (type === 'supermarket') markerEmoji = '🛒';
        else if (type === 'market') markerEmoji = '🍎';
        else if (type === 'pharmacy') markerEmoji = '💊';
        else if (type === 'fuel_station') markerEmoji = '⛽';
        else if (type === 'pos_agent') markerEmoji = '📱';
        else if (type === 'bukka' || type === 'restaurant') markerEmoji = '🍲';
        else if (type === 'mechanic' || type === 'vulcanizer') markerEmoji = '🔧';
        else if (type === 'generator_repair') markerEmoji = '⚡';
        
        const customIcon = L.divIcon({
            html: `<div style="font-size: 24px; cursor: pointer; text-shadow: 1px 1px 2px rgba(0,0,0,0.3);">${markerEmoji}</div>`,
            className: 'custom-div-icon',
            iconSize: [30, 30],
            iconAnchor: [15, 15]
        });
        
        const marker = L.marker([lat, lng], { icon: customIcon }).addTo(map);
        
        // Create popup content
        const popupContent = document.createElement('div');
        popupContent.className = 'custom-popup';
        
        const title = document.createElement('h3');
        title.textContent = place.name;
        popupContent.appendChild(title);
        
        const address = document.createElement('p');
        address.textContent = place.address;
        popupContent.appendChild(address);
        
        const detailsBtn = document.createElement('button');
        detailsBtn.textContent = 'View Details';
        detailsBtn.onclick = () => {
            window.selectPlace(place.id);
        };
        popupContent.appendChild(detailsBtn);
        
        marker.bindPopup(popupContent);
        currentMarkers.push(marker);
    });
}

/**
 * Fly to a specific location on the map
 * @param {L.Map} map 
 * @param {number} lat 
 * @param {number} lng 
 */
export function flyToLocation(map, lat, lng) {
    map.flyTo([lat, lng], 16);
}
