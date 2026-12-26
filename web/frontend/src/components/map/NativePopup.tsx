import React, { useEffect, useState } from 'react';
import { createPortal } from 'react-dom';
import L from 'leaflet';

interface NativePopupProps {
    map: L.Map;
    position: [number, number];
    children: React.ReactNode;
    maxWidth?: number;
    maxHeight?: number;
    minWidth?: number;
}

const NativePopup: React.FC<NativePopupProps> = ({ map, position, children, maxWidth, maxHeight, minWidth }) => {
    const [content] = useState(() => document.createElement('div'));

    useEffect(() => {
        const popup = L.popup({ maxWidth, maxHeight, minWidth })
            .setLatLng(position)
            .setContent(content);

        popup.openOn(map);

        return () => {
            map.closePopup(popup);
        };
    }, [map, position, content, maxWidth, maxHeight, minWidth]);

    return createPortal(children, content);
};

export default NativePopup;
