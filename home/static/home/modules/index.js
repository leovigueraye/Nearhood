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

    // 2. Geolocation / Profile scoping on load
    const homeLatAttr = document.body.getAttribute('data-home-lat');
    const homeLngAttr = document.body.getAttribute('data-home-lng');

    if (homeLatAttr && homeLngAttr && homeLatAttr !== '' && homeLngAttr !== '') {
        const homeLat = parseFloat(homeLatAttr);
        const homeLng = parseFloat(homeLngAttr);
        updateLocationAndFetch(homeLat, homeLng);
    } else if (navigator.geolocation) {
        navigator.geolocation.getCurrentPosition(
            (pos) => {
                const lat = pos.coords.latitude;
                const lng = pos.coords.longitude;
                updateLocationAndFetch(lat, lng);
            },
            (err) => {
                // Fallback to Abuja default
                updateLocationAndFetch(9.05785, 7.49508);
            }
        );
    } else {
        // Fallback to Abuja default
        updateLocationAndFetch(9.05785, 7.49508);
    }

    // 3. Category Pills Filtering
    const pills = document.querySelectorAll('.pill');
    pills.forEach(pill => {
        pill.addEventListener('click', (e) => {
            pills.forEach(p => p.classList.remove('active'));
            pill.classList.add('active');
            
            const category = pill.getAttribute('data-type');
            filterType.value = category;
            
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
        } else if (e.target === document.getElementById('broadcast-trip-modal')) {
            window.closeTripModal();
        } else if (e.target === document.getElementById('request-errand-modal')) {
            window.closeErrandModal();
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
                fetchPlaces();
                closeModalAndReset();
                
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

    // 6. Real-time Search by Name
    let searchTimeout = null;
    if (searchInput) {
        searchInput.addEventListener('input', () => {
            clearTimeout(searchTimeout);
            searchTimeout = setTimeout(() => {
                fetchPlaces();
            }, 300);
        });
    }

    // 7. Map Pan/Zoom
    MAP.on('dragend', () => {
        const center = MAP.getCenter();
        updateLocationAndFetch(center.lat, center.lng, false);
    });

    // 8. Mobile Bottom Tab Switching Navigation
    const tabMap = document.getElementById('tab-map');
    const tabList = document.getElementById('tab-list');
    const tabAlerts = document.getElementById('tab-alerts');
    const tabErrands = document.getElementById('tab-errands');
    const sidebar = document.querySelector('.sidebar');
    const mapSection = document.querySelector('.map-section');

    if (tabMap && tabList && tabAlerts && tabErrands) {
        tabMap.addEventListener('click', () => {
            setActiveTab('map');
        });
        tabList.addEventListener('click', () => {
            setActiveTab('list');
            setActiveSidebarTab('places');
        });
        tabAlerts.addEventListener('click', () => {
            setActiveTab('alerts');
            setActiveSidebarTab('alerts');
        });
        tabErrands.addEventListener('click', () => {
            setActiveTab('errands');
            setActiveSidebarTab('errands');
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
        } else if (tab === 'alerts') {
            tabAlerts.classList.add('active');
            sidebar.classList.remove('mobile-hidden');
            mapSection.classList.add('mobile-hidden');
        } else if (tab === 'errands') {
            tabErrands.classList.add('active');
            sidebar.classList.remove('mobile-hidden');
            mapSection.classList.add('mobile-hidden');
        }
    }

    // 9. Sidebar Sub-tab switching
    const sidebarTabPlaces = document.getElementById('sidebar-tab-places');
    const sidebarTabAlerts = document.getElementById('sidebar-tab-alerts');
    const sidebarTabErrands = document.getElementById('sidebar-tab-errands');
    const placesContainer = document.getElementById('places-container-section');
    const alertsContainer = document.getElementById('alerts-container-section');
    const errandsContainer = document.getElementById('errands-container-section');

    if (sidebarTabPlaces && sidebarTabAlerts && sidebarTabErrands) {
        sidebarTabPlaces.addEventListener('click', () => {
            setActiveSidebarTab('places');
        });
        sidebarTabAlerts.addEventListener('click', () => {
            setActiveSidebarTab('alerts');
        });
        sidebarTabErrands.addEventListener('click', () => {
            setActiveSidebarTab('errands');
        });
    }

    function setActiveSidebarTab(tab) {
        // Reset sub tab classes
        [sidebarTabPlaces, sidebarTabAlerts, sidebarTabErrands].forEach(btn => {
            btn.classList.remove('active');
            btn.style.color = 'var(--slate)';
            btn.style.borderBottom = '3px solid transparent';
        });

        // Hide all sections
        placesContainer.classList.add('d-none');
        alertsContainer.classList.add('d-none');
        errandsContainer.classList.add('d-none');

        if (tab === 'places') {
            sidebarTabPlaces.classList.add('active');
            sidebarTabPlaces.style.color = 'var(--primary)';
            sidebarTabPlaces.style.borderBottom = '3px solid var(--primary)';
            placesContainer.classList.remove('d-none');
            fetchPlaces();
        } else if (tab === 'alerts') {
            sidebarTabAlerts.classList.add('active');
            sidebarTabAlerts.style.color = 'var(--primary)';
            sidebarTabAlerts.style.borderBottom = '3px solid var(--primary)';
            alertsContainer.classList.remove('d-none');
            fetchAlerts();
        } else if (tab === 'errands') {
            sidebarTabErrands.classList.add('active');
            sidebarTabErrands.style.color = 'var(--primary)';
            sidebarTabErrands.style.borderBottom = '3px solid var(--primary)';
            errandsContainer.classList.remove('d-none');
            fetchErrands();
        }
    }

    // Set initial active tab on mobile on load
    if (window.innerWidth < 768) {
        setActiveTab('map');
    }

    // 10. Service Worker Registration
    if ('serviceWorker' in navigator) {
        window.addEventListener('load', () => {
            navigator.serviceWorker.register('/static/home/service-worker.js')
                .then(reg => console.log('ServiceWorker registered:', reg.scope))
                .catch(err => console.error('ServiceWorker registration failed:', err));
        });
    }

    // 11. Notifications dropdown & count badge
    const bellBtn = document.getElementById('notification-bell-btn');
    const bellDropdown = document.getElementById('notification-dropdown-container');

    if (bellBtn && bellDropdown) {
        // Fetch count on load
        fetchNotificationsCount();

        bellBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            const isOpen = !bellDropdown.classList.contains('d-none');
            if (isOpen) {
                bellDropdown.classList.add('d-none');
            } else {
                bellDropdown.classList.remove('d-none');
                // Fetch list using HTMX
                htmx.ajax('GET', '/api/notifications/dropdown_html/', {
                    target: '#notification-dropdown-container'
                });
            }
        });

        // Close dropdown on click outside
        document.addEventListener('click', (e) => {
            if (!bellDropdown.contains(e.target) && e.target !== bellBtn) {
                bellDropdown.classList.add('d-none');
            }
        });
    }

    function fetchNotificationsCount() {
        fetch('/api/notifications/dropdown_html/')
            .then(res => res.text())
            .then(html => {
                // Parse OOB badge HTML to populate unread badge immediately
                const parser = new DOMParser();
                const doc = parser.parseFromString(html, 'text/html');
                const badgeUpdate = doc.getElementById('notification-bell-badge-container');
                if (badgeUpdate) {
                    const badgeContainer = document.getElementById('notification-bell-badge-container');
                    if (badgeContainer) {
                        badgeContainer.innerHTML = badgeUpdate.innerHTML;
                    }
                }
            })
            .catch(err => console.error('Error fetching notification count:', err));
    }
});

/**
 * Update filter coordinates and fetch matching list updates
 */
function updateLocationAndFetch(lat, lng, centerMap = true) {
    if (centerMap) {
        MAP.setView([lat, lng], 15);
    }
    filterLat.value = lat;
    filterLng.value = lng;
    
    // Refresh whatever tab is currently active
    const alertsActive = document.getElementById('sidebar-tab-alerts').classList.contains('active');
    const errandsActive = document.getElementById('sidebar-tab-errands').classList.contains('active');
    
    if (alertsActive) {
        fetchAlerts();
    } else if (errandsActive) {
        fetchErrands();
    } else {
        fetchPlaces();
    }
}

/**
 * Fetch places
 */
function fetchPlaces() {
    const lat = filterLat.value;
    const lng = filterLng.value;
    const type = filterType.value;
    const search = searchInput.value;

    let url = `/api/stores/?lat=${lat}&lng=${lng}`;
    if (type) url += `&type=${type}`;
    if (search) url += `&search=${encodeURIComponent(search)}`;

    placeList.innerHTML = '<li class="loading-state">Fetching matching places...</li>';

    fetch(url, {
        headers: { 'Accept': 'application/json' }
    })
        .then(res => res.json())
        .then(data => {
            currentPlaces = data;
            plotPlacesOnMap(MAP, currentPlaces);
            fetchListHTML(lat, lng, type, search);
        })
        .catch(err => console.error('Error fetching places:', err));
}

function fetchListHTML(lat, lng, type, search) {
    let url = `/api/stores/?lat=${lat}&lng=${lng}`;
    if (type) url += `&type=${type}`;
    if (search) url += `&search=${encodeURIComponent(search)}`;
    
    fetch(url, {
        headers: {
            'HX-Request': 'true'
        }
    })
    .then(res => res.text())
    .then(html => {
        placeList.innerHTML = html;
        htmx.process(placeList);
    })
    .catch(err => console.error('Error fetching list HTML:', err));
}

/**
 * Fetch active alerts
 */
function fetchAlerts() {
    const lat = filterLat.value;
    const lng = filterLng.value;
    
    let url = `/api/reports/?lat=${lat}&lng=${lng}`;
    const alertsFeedList = document.getElementById('alerts-feed-list');
    
    if (alertsFeedList) {
        alertsFeedList.innerHTML = '<div class="loading-state">Fetching active alerts...</div>';
        
        fetch(url, {
            headers: {
                'HX-Request': 'true'
            }
        })
        .then(res => res.text())
        .then(html => {
            alertsFeedList.innerHTML = html;
            htmx.process(alertsFeedList);
        })
        .catch(err => {
            console.error('Error fetching alerts:', err);
            alertsFeedList.innerHTML = '<div class="empty-state">Failed to load alerts.</div>';
        });
    }
}

/**
 * Fetch errands and trips pooling feed
 */
function fetchErrands() {
    const lat = filterLat.value;
    const lng = filterLng.value;
    
    let url = `/api/trips/?lat=${lat}&lng=${lng}`;
    const errandsContainer = document.getElementById('errands-container-section');
    
    if (errandsContainer) {
        errandsContainer.innerHTML = '<div class="loading-state">Fetching errands and trips...</div>';
        
        fetch(url, {
            headers: {
                'HX-Request': 'true'
            }
        })
        .then(res => res.text())
        .then(html => {
            errandsContainer.innerHTML = html;
            htmx.process(errandsContainer);
        })
        .catch(err => {
            console.error('Error fetching errands:', err);
            errandsContainer.innerHTML = '<div class="empty-state">Failed to load errands and trips.</div>';
        });
    }
}

/**
 * Setup draggable marker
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

// Global window functions
window.selectPlace = function(id) {
    detailPanel.classList.add('open');
    htmx.ajax('GET', `/api/stores/${id}/detail_html/`, {
        target: '#place-detail-panel'
    });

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
    
    document.getElementById('modal-title').textContent = 'Edit Place Details';
    document.getElementById('modal-submit-btn').textContent = 'Update Place';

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

    addPlaceModal.classList.add('open');

    setupAddPlaceMarker(parseFloat(place.latitude), parseFloat(place.longitude));
};

window.goToPlaceOnMap = function(storeId) {
    const tabMap = document.getElementById('tab-map');
    if (tabMap && window.innerWidth < 768) {
        tabMap.click();
    }
    
    const place = currentPlaces.find(p => p.id === storeId);
    if (place) {
        window.selectPlace(storeId);
    } else {
        fetch(`/api/stores/${storeId}/`, {
            headers: { 'Accept': 'application/json' }
        })
        .then(res => res.json())
        .then(data => {
            currentPlaces.push(data);
            window.selectPlace(storeId);
        })
        .catch(err => {
            console.error('Error getting store coordinates:', err);
            window.selectPlace(storeId);
        });
    }
};

// Phase 3 Trip & Errand Modal operations
window.openTripForm = function() {
    const lat = filterLat.value;
    const lng = filterLng.value;
    const container = document.getElementById('trip-form-container');
    const modal = document.getElementById('broadcast-trip-modal');

    container.innerHTML = '<div class="loading-state">Loading form...</div>';
    modal.classList.add('open');

    fetch(`/api/trips/trip_form/?lat=${lat}&lng=${lng}`)
        .then(res => res.text())
        .then(html => {
            container.innerHTML = html;
            htmx.process(container);
        })
        .catch(err => {
            container.innerHTML = '<div class="empty-state">Error loading form.</div>';
        });
};

window.closeTripModal = function() {
    document.getElementById('broadcast-trip-modal').classList.remove('open');
};

window.openErrandForm = function(tripId = '', storeName = '') {
    const lat = filterLat.value;
    const lng = filterLng.value;
    const container = document.getElementById('errand-form-container');
    const modal = document.getElementById('request-errand-modal');

    container.innerHTML = '<div class="loading-state">Loading form...</div>';
    modal.classList.add('open');

    let url = `/api/wishlists/errand_form/?lat=${lat}&lng=${lng}`;
    if (tripId) {
        url += `&trip=${tripId}`;
    }

    fetch(url)
        .then(res => res.text())
        .then(html => {
            container.innerHTML = html;
            htmx.process(container);
        })
        .catch(err => {
            container.innerHTML = '<div class="empty-state">Error loading form.</div>';
        });
};

window.closeErrandModal = function() {
    document.getElementById('request-errand-modal').classList.remove('open');
};
