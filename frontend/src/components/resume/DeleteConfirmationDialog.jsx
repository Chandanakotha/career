import ConfirmationDialog from "@/components/common/ConfirmationDialog"

/**
 * Delete confirmation specialised for resumes.
 * @param {boolean} open
 * @param {(open:boolean)=>void} onOpenChange
 * @param {object|null} resume - the resume being deleted (for its name)
 * @param {()=>void} onConfirm
 */
export const DeleteConfirmationDialog = ({ open, onOpenChange, resume, onConfirm }) => {
  return (
    <ConfirmationDialog
      open={open}
      onOpenChange={onOpenChange}
      title="Delete resume?"
      description={
        resume
          ? `"${resume.resume_name}" and its file will be permanently deleted. This action cannot be undone.`
          : "This resume and its file will be permanently deleted. This action cannot be undone."
      }
      confirmText="Delete"
      cancelText="Cancel"
      variant="destructive"
      onConfirm={onConfirm}
    />
  )
}

export default DeleteConfirmationDialog
