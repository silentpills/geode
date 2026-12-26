import type { Layer } from "leaflet";
import { EditControl } from "react-leaflet-draw";

interface Props {
    mode: "marker" | "polygon";
    markerSelected: boolean;
    onSelect: (layer: Layer) => void;
    onDeleted: () => void;
    onMounted: () => void;
    setEditing: (editing: boolean) => void;
}

// The parent FeatureGroup owns the layers for both create and edit events.
export default function SelectionControl({
    mode, markerSelected, onSelect, onDeleted, onMounted, setEditing,
}: Props) {
    return (
        <EditControl
            position="topright"
            onCreated={({ layer }) => onSelect(layer)}
            onEdited={({ layers }) => {
                const [layer] = layers.getLayers();
                if (layer) onSelect(layer);
            }}
            onDeleted={onDeleted}
            onMounted={onMounted}
            onEditStart={() => setEditing(true)}
            onEditStop={() => setEditing(false)}
            onDeleteStart={() => setEditing(true)}
            onDeleteStop={() => setEditing(false)}
            draw={{
                rectangle: false,
                polyline: false,
                circle: false,
                marker: mode === "marker" && !markerSelected,
                circlemarker: false,
                polygon: mode === "polygon",
            }}
            edit={{ remove: true }}
        />
    );
}
