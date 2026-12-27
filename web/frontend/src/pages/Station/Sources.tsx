import {
    StationData,
    SourcesServerData,
    SourcesServerServiceData,
    SourcesFormatServiceData,
    SourcesFormatData,
    SourcesStationsData,
    SourcesStationsServiceData,
} from "@types";
import { useOutletContext } from "react-router-dom";
import {
    getSourcesServersService,
    getSourcesFormatsService,
    getSourcesStationsByStationIdService,
} from "@services";
import {
    CardContainer,
    StationChangeTryOrderModal,
    StationSourcesModal,
    Table,
    TableCard,
} from "@componentsReact";
import { showModal } from "@utils";
import { useAuth, useApi } from "@hooks";
import { useCallback, useEffect, useMemo, useState } from "react";
interface OutletContext {
    station: StationData;
}

const Sources = () => {
    const { station } = useOutletContext<OutletContext>();

    const { token, logout } = useAuth();

    const api = useApi(token, logout);

    const [modals, setModals] = useState<
        | {
              show: boolean;
              title: string;
              type: "add" | "edit" | "none";
          }
        | undefined
    >(undefined);

    const [loading, setLoading] = useState<boolean>(false);

    const [sourcesServers, setSourcesServers] = useState<
        SourcesServerData[] | undefined
    >(undefined);

    const [sourcesFormats, setSourcesFormats] = useState<
        SourcesFormatData[] | undefined
    >(undefined);

    const [sourcesStations, setSourcesStations] = useState<
        SourcesStationsData[]
    >([]);

    const [sourceStation, setSourceStation] = useState<
        SourcesStationsData | undefined
    >(undefined);

    const titles =
        sourcesStations.length > 0
            ? ["try_order", "server", "path",  "format"]
            : [];

    const getSourcesServers = useCallback(async () => {
        try {
            const res =
                await getSourcesServersService<SourcesServerServiceData>(api);
            if (res.statusCode === 200 && res.data) {
                setSourcesServers(res.data);
            }
        } catch (error) {
            console.error(error);
        }
    }, [api]);

    const getSourcesFormats = useCallback(async () => {
        try {
            const res =
                await getSourcesFormatsService<SourcesFormatServiceData>(api);
            if (res.statusCode === 200 && res.data) {
                setSourcesFormats(res.data);
            }
        } catch (error) {
            console.error(error);
        }
    }, [api]);

    const getSourcesStations = useCallback(async () => {
        try {
            const res =
                await getSourcesStationsByStationIdService<SourcesStationsServiceData>(
                    api,
                    station.network_code,
                    station.station_code,
                );
            if (res.statusCode === 200 && res.data) {
                const orderedSourcesStations = res.data.sort(
                    (a, b) => a.try_order - b.try_order,
                );
                setSourcesStations(orderedSourcesStations);
            }
        } catch (error) {
            console.error(error);
        }
    }, [api, station.network_code, station.station_code]);

    const handleCloseModal = () => {
        setModals(undefined);
        setSourceStation(undefined);
    };

    const handleEdit = () => {
        setModals({
            show: true,
            title: "Station Sources",
            type: "edit",
        });
    };

    const refetch = useCallback(() => {
        Promise.all([
            setLoading(true),
            getSourcesServers(),
            getSourcesStations(),
            getSourcesFormats(),
        ]).then(() => {
            setLoading(false);
        });
    }, [getSourcesServers, getSourcesStations, getSourcesFormats]);

    const data = useMemo(() => {
        if (!sourcesServers || !sourcesFormats) return [];
        return sourcesStations.map((source) => {
            const server = sourcesServers.find(
                (candidate) => candidate.server_id === source.server_id,
            );
            return [
                source.try_order.toString(),
                server ? server.fqdn + " " + server.protocol : "N/A",
                typeof source.path === "string" && source.path !== ""
                    ? source.path
                    : "* " + (server ? server.path : ""),
                source.format || "* " + (server ? server.format : ""),
            ];
        });
    }, [sourcesStations, sourcesServers, sourcesFormats]);

    useEffect(() => {
        refetch();
    }, [refetch]);

    useEffect(() => {
        if (modals?.show) {
            showModal(modals.title);
        }
    }, [modals]);

    return (
        <div className="">
            <h1 className="text-2xl font-base text-center">RINEX SOURCES</h1>
            <div className="flex flex-grow w-full justify-center pr-2 space-x-2 px-8 pb-4">
                <CardContainer title={""} height={false} addButton={false}>
                    <TableCard
                        title={"Sources"}
                        size={"100%"}
                        addButtonTitle="+ Source Station"
                        setModals={setModals}
                        addButton={true}
                        modalTitle="Station Sources"
                        secondAddButton={true}
                        secondAddButtonTitle="Swap Try Order"
                        secondModalTitle="Change Try Order"
                    >
                        <p className="text-sm italic text-gray-600 mb-2">Server default values are marked with "*",</p>
                        <Table
                            table="sources"
                            titles={titles ?? []}
                            body={data.length > 0 ? data : undefined}
                            loading={loading}
                            onClickFunction={handleEdit}
                            deleteRegister={false}
                            state={sourcesStations}
                            setState={setSourceStation}
                        />
                    </TableCard>
                </CardContainer>
            </div>
            {modals?.show && modals.title === "Station Sources" && (
                <StationSourcesModal
                    api={api}
                    sourcesServers={sourcesServers}
                    sourcesFormats={sourcesFormats}
                    sourceStation={sourceStation}
                    type={modals.type}
                    handleClose={handleCloseModal}
                    station={station}
                    refetch={refetch}
                />
            )}
            {modals?.show && modals.title === "Change Try Order" && (
                <StationChangeTryOrderModal
                    api={api}
                    sourcesServers={sourcesServers}
                    sourcesStations={sourcesStations}
                    handleCloseModal={() => {
                        setModals(undefined);
                        setSourceStation(undefined);
                    }}
                    refetch={refetch}
                />
            )}
        </div>
    );
};

export default Sources;
