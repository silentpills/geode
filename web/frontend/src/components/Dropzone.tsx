import { useDropzone } from "react-dropzone";
import { CloudArrowDownIcon } from "@heroicons/react/24/outline";

interface DropzoneProps {
    file: File | undefined;
    setFile: React.Dispatch<React.SetStateAction<File | undefined>>;
}

const Dropzone = ({ file, setFile }: DropzoneProps) => {
    const { getRootProps, getInputProps, fileRejections } = useDropzone({
        multiple: false,
        // Dropzone 20 accepts the first file in an oversized batch. Never
        // silently pick one station file or submit an older selection.
        onDrop: ([selected], rejected) => {
            setFile(rejected.length ? undefined : selected);
        },
    });

    return (
        <section className="w-full p-2">
            <div
                {...getRootProps({
                    className:
                        "w-full border-2 border-dashed cursor-pointer border-neutral-400 rounded-lg p-4 focus:border-violet-500 text-neutral-500",
                    style: {
                        flex: 1,
                        display: "flex",
                        flexDirection: "column",
                        alignItems: "center",
                        padding: "20px",
                        backgroundColor: "#fafafa",
                        outline: "none",
                        transition: "border .24s ease-in-out",
                    },
                })}
            >
                <input {...getInputProps()} />
                {file ? (
                    <div>
                        <p>{file.name}</p>
                        <p>{file.size} bytes</p>
                    </div>
                ) : (
                    <>
                        <CloudArrowDownIcon className="size-10" />
                        <p>
                            Drag 'n' drop station info file, or click to select
                            file
                        </p>
                    </>
                )}
            </div>
            {fileRejections.length > 0 && (
                <p role="alert">Select one station info file at a time.</p>
            )}
        </section>
    );
};

export default Dropzone;