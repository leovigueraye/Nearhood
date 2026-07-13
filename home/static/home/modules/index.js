import { addMap, plotPlacesOnMap, flyToLocation, clearMapMarkers } from './map.js';

let MAP = null;
let currentPlaces = [];
let editPlaceId = null;

// DOM elements
const searchInput = document.getElementById('search-input');
const placeList = document.getElementById('place-list');
const filterLat = document.getElementById('filter-lat');
const filterLng = document.getElementById('filter-lng');
const filterType = document.getElementById('filter-type');
const detailPanel = document.getElementById('place-detail-panel');
const addPlaceModal = document.getElementById('add-place-modal');
const addPlaceTrigger = document.getElementById('add-place-trigger');
const closeModalBtn = document.querySelector('.close-modal');
const addPlaceForm = document.getElementById('add-place-form');
const addLat = document.getElementById('add-lat');
const addLng = document.getElementById('add-lng');
const coordsStatus = document.getElementById('coordinates-status');

// Draggable marker for adding new places
let addPlaceMarker = null;

document.addEventListener('DOMContentLoaded', () => {
    // 1. Initialize Map
    MAP = addMap();

    // 2. Geolocation on load
    if (navigator.geolocation) {
        navigator.geolocation.getCurrentPosition(
            (pos) => {
                const lat = pos.coords.latitude;
                const lng = pos.coords.longitude;
                MAP.setView([lat, lng], 15);
                updateLocationAndFetch(lat, lng);
            },
            (err) => {
                // Fallback to body default home coords or Abuja
                const homeLat = parseFloat(document.body.getAttribute('data-home-lat')) || 9.05785;
                const homeLng = parseFloat(document.body.getAttribute('data-home-lng')) || 7.49508;
                updateLocationAndFetch(homeLat, homeLng);
            }
        );
    } else {
        const homeLat = parseFloat(document.body.getAttribute('data-home-lat')) || 9.05785;
        const homeLng = parseFloat(document.body.getAttribute('data-home-lng')) || 7.49508;
        updateLocationAndFetch(homeLat, homeLng);
    }

    // 3. Category Pills Filtering
    const pills = document.querySelectorAll('.pill');
    pills.forEach(pill => {
        pill.addEventListener('click', (e) => {
            pills.forEach(p => p.classList.remove('active'));
            pill.classList.add('active');
            
            const category = pill.getAttribute('data-type');
            filterType.value = category;
            
            // Trigger fetch
            fetchPlaces();
        });
    });

    // 4. Modal Triggers
    if (addPlaceTrigger) {
        addPlaceTrigger.onclick = () => {
            editPlaceId = null;
            document.getElementById('modal-title').textContent = 'Add a Neighborhood Place';
            document.getElementById('modal-submit-btn').textContent = 'Submit Place';
            addPlaceForm.reset();
            addPlaceModal.classList.add('open');
            setupAddPlaceMarker();
        };
    }

    if (closeModalBtn) {
        closeModalBtn.onclick = () => {
            closeModalAndReset();
        };
    }

    // Close modal on click outside
    window.onclick = (e) => {
        if (e.target === addPlaceModal) {
            closeModalAndReset();
        }
    };

    function closeModalAndReset() {
        addPlaceModal.classList.remove('open');
        removeAddPlaceMarker();
        addPlaceForm.reset();
        editPlaceId = null;
        document.getElementById('modal-title').textContent = 'Add a Neighborhood Place';
        document.getElementById('modal-submit-btn').textContent = 'Submit Place';
    }

    // 5. Submit Place Form via Ajax (Add & Edit)
    if (addPlaceForm) {
        addPlaceForm.addEventListener('submit', (e) => {
            e.preventDefault();
            const formData = new FormData(addPlaceForm);
            
            const isEdit = editPlaceId !== null;
            const url = isEdit ? `/api/stores/${editPlaceId}/` : '/api/stores/';
            const method = isEdit ? 'PATCH' : 'POST';

            fetch(url, {
                method: method,
                headers: {
                    'X-CSRFToken': document.querySelector('[name=csrfmiddlewaretoken]').value
                },
                body: formData
            })
            .then(res => {
                if (res.ok) {
                    return res.json();
                }
                return res.json().then(err => Promise.reject(err));
            })
            .then(data => {
                // Success! Re-fetch places, close modal, clear form
                fetchPlaces();
                closeModalAndReset();
                
                // Fly map to the added/edited place coordinate for instant feedback
                if (data.latitude && data.longitude) {
                    flyToLocation(MAP, data.latitude, data.longitude);
                }
                
                const msg = isEdit ? 'Place updated successfully!' : 'Place added successfully! Verification is now open to neighbors.';
                alert(msg);
            })
            .catch(err => {
                alert('Error processing place: ' + JSON.stringify(err));
            });
        });
    }

    // 6. Real-time Search by Name (Debounced input listener)
    let searchTimeout = null;
    if (searchInput) {
        searchInput.addEventListener('input', () => {
            clearTimeout(searchTimeout);
            searchTimeout = setTimeout(() => {
                fetchPlaces();
            }, 300);
        });
    }

    // 7. Map Pan/Zoom to update lists (Optional but nice)
    MAP.on('dragend', () => {
        const center = MAP.getCenter();
        updateLocationAndFetch(center.lat, center.lng, false);
    });

    // 8. Mobile Tab Switching Navigation
    const tabMap = document.getElementById('tab-map');
    const tabList = document.getElementById('tab-list');
    const tabAdd = document.getElementById('tab-add');
    const sidebar = document.querySelector('.sidebar');
    const mapSection = document.querySelector('.map-section');

    if (tabMap && tabList) {
        tabMap.addEventListener('click', () => {
            setActiveTab('map');
        });
        tabList.addEventListener('click', () => {
            setActiveTab('list');
        });
    }

    if (tabAdd) {
        tabAdd.addEventListener('click', () => {
            editPlaceId = null;
            document.getElementById('modal-title').textContent = 'Add a Neighborhood Place';
            document.getElementById('modal-submit-btn').textContent = 'Submit Place';
            addPlaceForm.reset();
            addPlaceModal.classList.add('open');
            setupAddPlaceMarker();
        });
    }

    function setActiveTab(tab) {
        document.querySelectorAll('.nav-tab').forEach(btn => btn.classList.remove('active'));
        if (tab === 'map') {
            tabMap.classList.add('active');
            sidebar.classList.add('mobile-hidden');
            mapSection.classList.remove('mobile-hidden');
            if (MAP) {
                setTimeout(() => {
                    MAP.invalidateSize();
                }, 100);
            }
        } else if (tab === 'list') {
            tabList.classList.add('active');
            sidebar.classList.remove('mobile-hidden');
            mapSection.classList.add('mobile-hidden');
        }
    }

    // Set initial active tab on mobile on load
    if (window.innerWidth < 768) {
        setActiveTab('map');
    }
});

/**
 * Update filter coordinates and fetch nearby places
 */
function updateLocationAndFetch(lat, lng, centerMap = true) {
    if (centerMap) {
        MAP.setView([lat, lng], 15);
    }
    filterLat.value = lat;
    filterLng.value = lng;
    
    // Set search coordinates
    fetchPlaces();
}

/**
 * Fetch places from API based on current filters
 */
function fetchPlaces() {
    const lat = filterLat.value;
    const lng = filterLng.value;
    const type = filterType.value;
    const search = searchInput.value;

    let url = `/api/stores/?lat=${lat}&lng=${lng}`;
    if (type) url += `&type=${type}`;
    if (search) url += `&search=${encodeURIComponent(search)}`;

    // Set loading state in UI
    placeList.innerHTML = '<li class="loading-state">Fetching matching places...</li>';

    fetch(url, {
        headers: { 'Accept': 'application/json' }
    })
        .then(res => res.json())
        .then(data => {
            currentPlaces = data;
            
            // Plot on Leaflet map
            plotPlacesOnMap(MAP, currentPlaces);
            
            // Render the HTML cards in the sidebar list
            fetchListHTML(lat, lng, type, search);
        })
        .catch(err => console.error('Error fetching places:', err));
}

function fetchListHTML(lat, lng, type, search) {
    let url = `/api/stores/?lat=${lat}&lng=${lng}`;
    if (type) url += `&type=${type}`;
    if (search) url += `&search=${encodeURIComponent(search)}`;
    
    // Request HTML partial from the HTMX-aware backend
    fetch(url, {
        headers: {
            'HX-Request': 'true'
        }
    })
    .then(res => res.text())
    .then(html => {
        placeList.innerHTML = html;
        // Process new elements with HTMX
        htmx.process(placeList);
    })
    .catch(err => console.error('Error fetching list HTML:', err));
}

/**
 * Setup draggable marker for setting coords when adding new place
 */
function setupAddPlaceMarker(lat = null, lng = null) {
    removeAddPlaceMarker();

    let markerLat = lat;
    let markerLng = lng;

    if (!markerLat || !markerLng) {
        const center = MAP.getCenter();
        markerLat = center.lat;
        markerLng = center.lng;
    }

    addLat.value = markerLat;
    addLng.value = markerLng;
    coordsStatus.innerHTML = `📍 Coords: ${markerLat.toFixed(4)}, ${markerLng.toFixed(4)}. Drag marker or click map to adjust.`;

    addPlaceMarker = L.marker([markerLat, markerLng], {
        draggable: true,
        icon: L.divIcon({
            html: '<div style="font-size: 32px; filter: drop-shadow(1px 2px 3px rgba(0,0,0,0.4));">📍</div>',
            className: 'add-marker-icon',
            iconSize: [40, 40],
            iconAnchor: [20, 40]
        })
    }).addTo(MAP);

    addPlaceMarker.on('dragend', () => {
        const pos = addPlaceMarker.getLatLng();
        addLat.value = pos.lat.toFixed(6);
        addLng.value = pos.lng.toFixed(6);
        coordsStatus.innerHTML = `📍 Coords adjusted: ${pos.lat.toFixed(4)}, ${pos.lng.toFixed(4)}`;
    });

    MAP.on('click', onMapClickForCoords);
}

function onMapClickForCoords(e) {
    if (addPlaceMarker) {
        addPlaceMarker.setLatLng(e.latlng);
        addLat.value = e.latlng.lat.toFixed(6);
        addLng.value = e.latlng.lng.toFixed(6);
        coordsStatus.innerHTML = `📍 Coords set by click: ${e.latlng.lat.toFixed(4)}, ${e.latlng.lng.toFixed(4)}`;
    }
}

function removeAddPlaceMarker() {
    if (addPlaceMarker) {
        addPlaceMarker.remove();
        addPlaceMarker = null;
    }
    MAP.off('click', onMapClickForCoords);
}

// Global functions exposed to window
window.selectPlace = function(id) {
    // Open details panel
    detailPanel.classList.add('open');
    
    // Fetch details HTML via HTMX
    htmx.ajax('GET', `/api/stores/${id}/detail_html/`, {
        target: '#place-detail-panel'
    });

    // Fly to place coordinates
    const place = currentPlaces.find(p => p.id === id);
    if (place && place.latitude && place.longitude) {
        flyToLocation(MAP, place.latitude, place.longitude);
    }
};

window.closePlacePanel = function() {
    detailPanel.classList.remove('open');
};

window.editPlace = function(id) {
    const place = currentPlaces.find(p => p.id === id);
    if (!place) return;

    editPlaceId = id;
    
    // Update Modal UI labels
    document.getElementById('modal-title').textContent = 'Edit Place Details';
    document.getElementById('modal-submit-btn').textContent = 'Update Place';

    // Pre-fill fields
    document.getElementById('add-name').value = place.name;
    document.getElementById('add-type').value = place.store_type || '';
    document.getElementById('add-city').value = place.city || '';
    document.getElementById('add-address').value = place.address || '';
    document.getElementById('add-phone').value = place.phone && place.phone !== 'N/A' ? place.phone : '';
    document.getElementById('add-whatsapp').value = place.whatsapp || '';
    document.getElementById('add-description').value = place.description || '';
    document.getElementById('add-neighborhood').value = place.neighborhood || '';
    document.getElementById('add-lat').value = place.latitude;
    document.getElementById('add-lng').value = place.longitude;

    // Open modal
    addPlaceModal.classList.add('open');

    // Position draggable marker
    setupAddPlaceMarker(parseFloat(place.latitude), parseFloat(place.longitude));
};
